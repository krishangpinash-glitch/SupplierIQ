import numpy as np
from app.ai.risk_engine import rule_assessment,hybrid_assessment,classify
from app.ai.train import train_model,generate_data
from app.ai.explain import narrative
from app.ai.recommender import recommend
from app.ai.anomaly import detect_anomaly
from app.ai.trend import predict_trend
from app.ai.nl_search import parse_query,validate_filters

def good():return {'on_time_delivery_pct':98,'quality_rating':5,'complaint_count':0,'financial_stability':5,'compliance_status':'Compliant','has_gst':True,'has_licence':True,'certificates':{'IATF 16949':True,'ISO 9001':True},'category':'Spare Parts','years_in_business':12}
def test_missing_iatf_hard_flag():
 d=good();d['certificates']['IATF 16949']=False;r=rule_assessment(d);assert r['hard_flags'] and any(x['points']==40 for x in r['reasons'])
def test_missing_iso_hard_flag():
 d=good();d['certificates']['ISO 9001']=False;assert 'ISO 9001' in rule_assessment(d)['hard_flags'][0]
def test_missing_gst_points():
 d=good();d['has_gst']=False;assert any(x['points']==20 for x in rule_assessment(d)['reasons'])
def test_missing_licence_points():
 d=good();d['has_licence']=False;assert any(x['factor']=='Business licence' and x['points']==20 for x in rule_assessment(d)['reasons'])
def test_complaint_bands():
 for n,p in [(0,0),(1,10),(3,20),(5,30)]:d=good();d['complaint_count']=n;r=rule_assessment(d);assert any(x['factor']=='Quality complaints' and x['points']==p for x in r['reasons']) if p else not any(x['factor']=='Quality complaints' for x in r['reasons'])
def test_delivery_bands():
 for n,p in [(97,-5),(90,0),(75,12),(60,25)]:d=good();d['on_time_delivery_pct']=n;assert any(x['factor']=='On-time delivery' and x['points']==p for x in rule_assessment(d)['reasons'])
def test_quality_bands():
 for n,p in [(5,-5),(3,5),(1,15)]:d=good();d['quality_rating']=n;assert next(x['points'] for x in rule_assessment(d)['reasons'] if x['factor']=='Quality rating')==p
def test_financial_bands():
 for n,p in [(4,-3),(3,3),(1,15)]:d=good();d['financial_stability']=n;assert next(x['points'] for x in rule_assessment(d)['reasons'] if x['factor']=='Financial stability')==p
def test_compliance_hard_flag():
 d=good();d['compliance_status']='Non-Compliant';assert 'Non-Compliant status' in rule_assessment(d)['hard_flags']
def test_bonus():assert any(x['points']==-10 for x in rule_assessment(good())['reasons'])
def test_clamp_zero():
 d=good();assert rule_assessment(d)['rule_score']>=0
def test_clamp_100():
 d=good();d.update(has_gst=False,has_licence=False,complaint_count=100,on_time_delivery_pct=0,quality_rating=1,financial_stability=1,compliance_status='Non-Compliant');assert rule_assessment(d)['rule_score']<=100
def test_threshold_boundaries():assert classify(29.99)=='Low' and classify(30)=='Medium' and classify(59.99)=='Medium' and classify(60)=='High'
def test_hard_flag_override():
 class P:
  classes_=np.array(['Low','Medium','High'])
  def predict_proba(self,x):return np.array([[.99,.01,0]])
 d=good();d['certificates']['IATF 16949']=False;r=hybrid_assessment(d,P());assert r['risk_level']=='High' and r['hard_flag_override']
def test_hybrid_blend_math():
 class P:
  classes_=np.array(['Low','Medium','High'])
  def predict_proba(self,x):return np.array([[0,0,1]])
 r=hybrid_assessment(good(),P(),blend_weights={'rule':.6,'ml':.4});assert abs(r['final_score']-(.6*r['rule_score']+40))<.01
def test_ml_off_rule_only():
 r=hybrid_assessment(good(),None,ml_enabled=False);assert r['final_score']==r['rule_score']
def test_model_training_accuracy():
 m,meta=train_model();assert meta['accuracy']>=.85 and meta['dataset_size']==3000

def test_model_prediction_stable():
 m,_=train_model();x,_=generate_data(5);assert np.allclose(m.predict_proba(x),m.predict_proba(x))
def test_narrative_has_level_score_driver():
 r={'risk_level':'High','final_score':80,'confidence':.8,'hard_flags':[],'reasons':[]};t=narrative('Demo',r,[{'feature':'Delivery Rate'}]);assert 'High' in t and '80' in t and 'delivery rate' in t

def test_recommender_cert_first():
 d=good();d['certificates']['IATF 16949']=False;r=hybrid_assessment(d);assert 'IATF 16949' in recommend(d,r)[0]['action']
def test_anomaly_contradictory():assert detect_anomaly({'on_time_delivery_pct':100,'complaint_count':8})['detected']
def test_anomaly_normal():assert not detect_anomaly(good())['detected']
def test_trend_deteriorating():assert predict_trend([10,30,55])['trend']=='Deteriorating'
def test_trend_insufficient():assert predict_trend([10,20])['trend']=='Insufficient data'
def test_nl_high_electronics_pune():assert parse_query('high risk electronic suppliers in Pune')=={'risk_level':'High','category':'Electronic Components','city':'Pune'}
def test_nl_pending_expired():assert parse_query('pending suppliers with expired certificates')['expired_certificates']
def test_nl_approved_low_logistics():
 r=parse_query('show approved low risk logistics suppliers');assert r['status']=='Approved' and r['risk_level']=='Low' and r['category']=='Logistics'
def test_nl_complaints():assert parse_query('suppliers with complaints')['complaints']
def test_nl_spare_parts():assert parse_query('medium risk spare parts')['category']=='Spare Parts'
def test_nl_raw_materials():assert parse_query('raw materials in Mumbai')['category']=='Raw Materials'
def test_nl_unknown_safe():assert validate_filters(parse_query('flibbertigibbet unknown'))=={}
def test_filter_whitelist():assert validate_filters({'raw_sql':'drop','status':'Approved','category':'Alien'})=={'status':'Approved'}
def test_feature_contribution_function_runs():
 m,_=train_model();from app.ai.explain import explain_contributions;assert len(explain_contributions(good(),m))==5
