import numpy as np
from .features import FEATURES, extract_features
from .train import generate_data

def explain_contributions(data, model, medians=None):
    if model is None: return []
    base=extract_features(data); classes=list(model.classes_)
    if medians is None:
        training_x, _ = generate_data(3000, 42)
        medians = np.median(training_x, axis=0)
    def score(x):
        p=model.predict_proba([x])[0]; d=dict(zip(classes,p)); return 100*(.5*d.get('Medium',0)+d.get('High',0))
    original=score(base); medians=np.asarray(medians)
    impacts=[]
    for i,name in enumerate(FEATURES):
        altered=base.copy(); altered[i]=medians[i]; impacts.append({'feature':name.replace('_',' ').title(),'contribution':round(original-score(altered),2)})
    return sorted(impacts,key=lambda x:abs(x['contribution']),reverse=True)[:5]

def narrative(name, result, drivers=None):
    drivers=drivers or []
    top=drivers[0]['feature'].lower() if drivers else (result.get('reasons') or [{'factor':'overall performance'}])[0]['factor'].lower()
    flags=', '.join(result.get('hard_flags',[])) or 'no hard compliance flags'
    return f"{name} is classified {result['risk_level']} Risk (score {result['final_score']:.0f}/100). The main risk driver is {top}. The rule assessment identified {flags}. The model estimates {result.get('confidence',1):.0%} confidence; procurement management should review the supporting evidence before deciding."
