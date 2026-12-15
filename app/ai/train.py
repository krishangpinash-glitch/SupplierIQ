"""Deterministic synthetic model training: python -m app.ai.train"""
import json, os
from datetime import datetime, timezone
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, IsolationForest
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from joblib import dump
from .features import FEATURES, CATEGORIES
from .risk_engine import rule_assessment, classify
BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MODEL_PATH = os.path.join(BASE, 'models', 'risk_model.joblib')
ANOMALY_PATH = os.path.join(BASE, 'models', 'anomaly_model.joblib')
META_PATH = os.path.join(BASE, 'models', 'metadata.json')
_TRAIN_CACHE = None

def generate_data(n=3000, seed=42):
    rng=np.random.default_rng(seed); X=[]; y=[]
    for _ in range(n):
        d={'on_time_delivery_pct':float(np.clip(rng.normal(91,12),35,100)), 'quality_rating':int(rng.choice([1,2,3,4,5],p=[.05,.1,.2,.4,.25])), 'complaint_count':int(min(rng.poisson(2),12)), 'financial_stability':int(rng.choice([1,2,3,4,5],p=[.05,.1,.25,.4,.2])), 'compliance_status':rng.choice(['Compliant','Partially Compliant','Non-Compliant'],p=[.65,.25,.1]), 'has_gst':bool(rng.random()>.07),'has_licence':bool(rng.random()>.08),'certificates':{'IATF 16949':bool(rng.random()>.15),'ISO 9001':bool(rng.random()>.12)},'category':str(rng.choice(CATEGORIES)),'years_in_business':int(rng.integers(1,35))}
        r=rule_assessment(d); label=classify(r['rule_score'])
        if rng.random()<.05: label=str(rng.choice(['Low','Medium','High']))
        from .features import extract_features
        X.append(extract_features(d)); y.append(label)
    return np.asarray(X),np.asarray(y)

def train_model(seed=42):
    global _TRAIN_CACHE
    if _TRAIN_CACHE is not None and seed == 42: return _TRAIN_CACHE
    X,y=generate_data(3000,seed); Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=seed,stratify=y)
    model=GradientBoostingClassifier(n_estimators=100,max_depth=3,learning_rate=.05,random_state=seed).fit(Xtr,ytr)
    pred=model.predict(Xte); cv= cross_val_score(GradientBoostingClassifier(n_estimators=100,max_depth=3,learning_rate=.05,random_state=seed),X,y,cv=StratifiedKFold(5,shuffle=True,random_state=seed),scoring='accuracy')
    metrics={'version':'1.0.0','trained_at':datetime.now(timezone.utc).isoformat(),'dataset_size':len(X),'accuracy':float(accuracy_score(yte,pred)),'macro_f1':float(f1_score(yte,pred,average='macro')),'confusion_matrix':confusion_matrix(yte,pred,labels=['Low','Medium','High']).tolist(),'cv_accuracy_mean':float(cv.mean()),'cv_accuracy_std':float(cv.std()),'feature_importances':dict(zip(FEATURES,model.feature_importances_.tolist())),'features':FEATURES,'classes':['Low','Medium','High']}
    os.makedirs(os.path.dirname(MODEL_PATH),exist_ok=True); dump(model,MODEL_PATH); dump(make_pipeline(StandardScaler(),IsolationForest(contamination=.035,random_state=seed)).fit(Xtr),ANOMALY_PATH)
    with open(META_PATH,'w') as f: json.dump(metrics,f,indent=2)
    model.model_version=metrics['version']
    _TRAIN_CACHE=(model,metrics)
    return model,metrics

def load_model():
    if not os.path.exists(MODEL_PATH): train_model()
    from joblib import load
    model=load(MODEL_PATH); model.model_version='1.0.0'; return model

if __name__=='__main__':
    _,m=train_model(); print(json.dumps(m,indent=2))
