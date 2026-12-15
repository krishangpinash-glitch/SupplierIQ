"""Create demo accounts and 30 realistic suppliers with 3-6 assessment records."""
import random, json
from datetime import datetime, timedelta, date
from app import create_app
from app.extensions import db
from app.models import User, Supplier, Document, Assessment, AuditLog, Setting
from app.ai.train import load_model
from app.ai.risk_engine import hybrid_assessment
from app.ai.explain import narrative, explain_contributions
from app.ai.anomaly import detect_anomaly
app=create_app()
with app.app_context():
    db.drop_all(); db.create_all(); random.seed(27)
    admin=User(username='admin',role='admin'); admin.set_password('Admin@12345'); db.session.add(admin)
    managers=[]
    for name,pw in [('manager1','Manager@123'),('manager2','Manager@123')]:
        u=User(username=name,role='procurement_manager');u.set_password(pw);db.session.add(u);managers.append(u)
    for k,v in [('threshold_low','30'),('threshold_high','60'),('ml_enabled','true'),('llm_enabled','false'),('anomaly_enabled','true')]:db.session.add(Setting(key=k,value=v))
    db.session.flush(); model=load_model()
    categories=['Raw Materials','Spare Parts','Electronic Components','Logistics','Other']; cities=['Bengaluru','Pune','Chennai','Mumbai','Hyderabad','Ahmedabad','Gurugram','Noida']
    for i in range(30):
        s=Supplier(name=f"{['Apex','Nova','Prime','Vertex','Zenith'][i%5]} {['Auto Parts','Industrial Systems','Components','Logistics','Materials'][i%5]} {i+1:02d}",contact_person=f'Contact {i+1}',email=f'supplier{i+1}@example.com',phone=f'+91{9000000000+i}',registration_number=f'GSTREG{i+1:05d}',category=categories[i%5],city=cities[i%len(cities)],state='Karnataka' if cities[i%len(cities)]=='Bengaluru' else 'Maharashtra',years_in_business=random.randint(1,30),status=['Pending','Approved','Rejected','Documents Requested'][i%4]);db.session.add(s);db.session.flush()
        mandatory_missing=(i%7==0); docs={}
        for typ in ['GST registration','Business licence','ISO 9001','IATF 16949','ISO 14001']:
            submitted=not (mandatory_missing and typ in ['IATF 16949']) and random.random()>.12
            expiry=date.today()-timedelta(days=30) if i%9==0 and typ=='ISO 14001' else date.today()+timedelta(days=random.randint(30,700))
            d=Document(supplier_id=s.id,document_type=typ,submitted=submitted,certificate_number=f'{typ[:3].upper()}-{i+1}' if submitted else None,expiry_date=expiry if submitted else None);db.session.add(d);docs[typ]=bool(submitted and expiry>=date.today())
        db.session.flush()
        for j in range(random.randint(3,6)):
            data={'name':s.name,'category':s.category,'years_in_business':s.years_in_business,'has_gst':docs['GST registration'],'has_licence':docs['Business licence'],'certificates':{'IATF 16949':docs['IATF 16949'],'ISO 9001':docs['ISO 9001'],'ISO 14001':docs['ISO 14001']},'on_time_delivery_pct':random.choice([68,78,88,94,97,99]),'quality_rating':random.choice([1,2,3,4,5]),'complaint_count':random.randint(0,7),'financial_stability':random.randint(1,5),'compliance_status':random.choice(['Compliant','Partially Compliant','Non-Compliant'])}
            res=hybrid_assessment(data,model); drivers=explain_contributions(data,model);res['drivers']=drivers;res['narrative']=narrative(s.name,res,drivers); anomaly=detect_anomaly(data)
            a=Assessment(supplier_id=s.id,assessor_id=managers[i%2].id,on_time_delivery_pct=data['on_time_delivery_pct'],quality_rating=data['quality_rating'],complaint_count=data['complaint_count'],financial_stability=data['financial_stability'],compliance_status=data['compliance_status'],rule_score=res['rule_score'],ml_score=res['ml_score'],final_score=res['final_score'],risk_level=res['risk_level'],confidence=res['confidence'],model_version=res['model_version'],explanation_json=json.dumps(res),anomaly_json=json.dumps(anomaly),created_at=datetime.utcnow()-timedelta(days=(5-j)*25));db.session.add(a)
        db.session.flush();db.session.add(AuditLog(supplier_id=s.id,user_id=managers[i%2].id,action='Registered',comment='Seeded demonstration supplier.'))
    db.session.commit()
    print('Seed complete: admin / Admin@12345; manager1 / Manager@123; manager2 / Manager@123')
