import json
from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import current_user
from ..extensions import db
from ..models import Supplier, Document, Assessment, AuditLog, Setting, User
from ..forms import SupplierForm, AssessmentForm, DecisionForm
from ..decorators import roles_required
from ..ai.train import load_model
from ..ai.risk_engine import hybrid_assessment
from ..ai.explain import explain_contributions, narrative
from ..ai.recommender import recommend
from ..ai.anomaly import detect_anomaly
from ..ai.trend import predict_trend
from ..ai.similarity import similar_suppliers
from ..ai.llm import polish_summary
bp=Blueprint('suppliers',__name__,url_prefix='/suppliers')
DOC_TYPES=['GST registration','Business licence','ISO 9001','IATF 16949','ISO 14001']

def supplier_data(s, a=None):
    docs={d.document_type:d.valid for d in s.documents}; expired_count=sum(1 for d in s.documents if d.submitted and d.expiry_date and d.expiry_date < date.today()); certs={'ISO 9001':docs.get('ISO 9001',False),'IATF 16949':docs.get('IATF 16949',False),'ISO 14001':docs.get('ISO 14001',False)}
    a=a or s.latest_assessment
    return {'name':s.name,'category':s.category,'years_in_business':s.years_in_business,'has_gst':docs.get('GST registration',False),'has_licence':docs.get('Business licence',False),'certificates':certs,'expired_certs_count':expired_count,'on_time_delivery_pct':a.on_time_delivery_pct if a else 0,'quality_rating':a.quality_rating if a else 1,'complaint_count':a.complaint_count if a else 0,'financial_stability':a.financial_stability if a else 1,'compliance_status':a.compliance_status if a else 'Partially Compliant'}

def save_audit(s,action,comment,details=''):
    db.session.add(AuditLog(supplier_id=s.id,user_id=current_user.id,action=action,comment=comment,details=details))
@bp.route('/new',methods=['GET','POST'])
@roles_required('admin','procurement_manager')
def create():
    form=SupplierForm()
    if form.validate_on_submit():
        if Supplier.query.filter_by(registration_number=form.registration_number.data).first():flash('Registration number already exists.','danger')
        else:
            s=Supplier(**{k:getattr(form,k).data for k in ['name','contact_person','email','phone','registration_number','category','city','state','years_in_business']}); db.session.add(s); db.session.flush()
            for t in DOC_TYPES:db.session.add(Document(supplier_id=s.id,document_type=t,submitted=False))
            save_audit(s,'Registered','Supplier registered.'); db.session.commit(); flash('Supplier registered. Add documents and run an assessment.','success'); return redirect(url_for('suppliers.detail',supplier_id=s.id))
    return render_template('supplier_form.html',form=form)
@bp.route('/<int:supplier_id>',methods=['GET'])
@roles_required('admin','procurement_manager')
def detail(supplier_id):
    s=Supplier.query.get_or_404(supplier_id); data=supplier_data(s); latest=s.latest_assessment
    explanation=json.loads(latest.explanation_json) if latest else None
    actions=recommend(data,explanation or {'risk_level':'Unassessed'}) if latest else []
    if explanation and Setting.query.get('llm_enabled') and Setting.query.get('llm_enabled').value=='true':
        explanation['narrative'], explanation['summary_label'] = polish_summary(explanation.get('narrative',''))
    candidates=[]
    for other in Supplier.query.filter(Supplier.id != s.id).all():
        od=supplier_data(other); od.update({'id':other.id,'name':other.name,'status':other.status,'risk_level':other.risk_level})
        candidates.append(od)
    benchmark=similar_suppliers({**data,'id':s.id},candidates)
    trend=predict_trend([a.final_score for a in s.assessments]); anomaly=json.loads(latest.anomaly_json) if latest else {'detected':False,'reasons':[]}
    if Supplier.query.filter(Supplier.phone==s.phone, Supplier.id!=s.id).first():
        anomaly['detected']=True; anomaly.setdefault('reasons',[]).append('Phone number is shared with another supplier; verify duplicate records.')
    logs=AuditLog.query.filter_by(supplier_id=s.id).order_by(AuditLog.created_at.desc()).all()
    return render_template('supplier_detail.html',supplier=s,data=data,latest=latest,explanation=explanation,actions=actions,trend=trend,anomaly=anomaly,logs=logs,decision_form=DecisionForm(),doc_types=DOC_TYPES,benchmark=benchmark)
@bp.route('/<int:supplier_id>/documents',methods=['POST'])
@roles_required('admin','procurement_manager')
def documents(supplier_id):
    s=Supplier.query.get_or_404(supplier_id)
    for d in s.documents:
        d.submitted=request.form.get(f'submitted_{d.id}')=='on'; d.certificate_number=request.form.get(f'number_{d.id}','').strip() or None
        exp=request.form.get(f'expiry_{d.id}',''); d.expiry_date=date.fromisoformat(exp) if exp else None
    if s.status=='Documents Requested':s.status='Pending'
    save_audit(s,'Documents updated','Supplier document register updated.'); db.session.commit(); flash('Documents updated; expired certificates are treated as invalid.','success'); return redirect(url_for('suppliers.detail',supplier_id=s.id))
@bp.route('/<int:supplier_id>/assess',methods=['GET','POST'])
@roles_required('admin','procurement_manager')
def assess(supplier_id):
    s=Supplier.query.get_or_404(supplier_id); form=AssessmentForm()
    if form.validate_on_submit():
        data=supplier_data(s); data.update({k:getattr(form,k).data for k in ['on_time_delivery_pct','quality_rating','complaint_count','financial_stability','compliance_status']})
        model=load_model(); ml_enabled=Setting.query.get('ml_enabled'); enabled=ml_enabled.value!='false' if ml_enabled else True
        thresholds={'low':int((Setting.query.get('threshold_low').value if Setting.query.get('threshold_low') else 30)),'high':int((Setting.query.get('threshold_high').value if Setting.query.get('threshold_high') else 60))}
        result=hybrid_assessment(data,model,thresholds,enabled); drivers=explain_contributions(data,model); result['drivers']=drivers; result['narrative']=narrative(s.name,result,drivers)
        anomaly=detect_anomaly(data)
        a=Assessment(supplier_id=s.id,assessor_id=current_user.id,on_time_delivery_pct=data['on_time_delivery_pct'],quality_rating=data['quality_rating'],complaint_count=data['complaint_count'],financial_stability=data['financial_stability'],compliance_status=data['compliance_status'],rule_score=result['rule_score'],ml_score=result['ml_score'],final_score=result['final_score'],risk_level=result['risk_level'],confidence=result['confidence'],model_version=result['model_version'],explanation_json=json.dumps(result),anomaly_json=json.dumps(anomaly))
        db.session.add(a); save_audit(s,'Assessment created','New risk assessment completed.',json.dumps({k:result.get(k) for k in ['model_version','rule_score','ml_score','final_score','confidence']})); db.session.commit(); flash(f"Assessment complete: {result['risk_level']} risk ({result['final_score']:.1f}/100).",'success'); return redirect(url_for('suppliers.detail',supplier_id=s.id))
    return render_template('assessment_form.html',form=form,supplier=s)
@bp.route('/<int:supplier_id>/decision',methods=['POST'])
@roles_required('admin','procurement_manager')
def decision(supplier_id):
    s=Supplier.query.get_or_404(supplier_id); form=DecisionForm()
    if form.validate_on_submit():
        if form.action.data=='Approved' and s.risk_level=='High' and request.form.get('confirm_high')!='yes':flash('High-risk approval requires explicit confirmation.','warning'); return redirect(url_for('suppliers.detail',supplier_id=s.id))
        s.status=form.action.data; latest=s.latest_assessment
        details=json.dumps({'model_version':latest.model_version,'rule_score':latest.rule_score,'ml_score':latest.ml_score,'final_score':latest.final_score,'confidence':latest.confidence}) if latest else ''
        save_audit(s,form.action.data,form.comment.data,details); db.session.commit(); flash(f'Supplier status updated to {s.status}.','success')
    else:flash('A decision comment is required.','danger')
    return redirect(url_for('suppliers.detail',supplier_id=s.id))
