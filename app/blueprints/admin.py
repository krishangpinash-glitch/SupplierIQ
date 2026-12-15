import json
from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..extensions import db
from ..models import User, Supplier, Setting
from ..forms import UserForm, SettingsForm
from ..decorators import roles_required
bp=Blueprint('admin',__name__,url_prefix='/admin')
@bp.route('/users',methods=['GET','POST'])
@roles_required('admin')
def users():
    form=UserForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():flash('Username already exists.','danger')
        else:
            u=User(username=form.username.data,role='procurement_manager'); u.set_password(form.password.data); db.session.add(u); db.session.commit(); flash('Manager account created.','success')
    return render_template('users.html',form=form,users=User.query.order_by(User.username).all())
@bp.route('/users/<int:user_id>/toggle',methods=['POST'])
@roles_required('admin')
def toggle_user(user_id):
    u=User.query.get_or_404(user_id)
    if u.role!='admin':u.active=not u.active; db.session.commit(); flash('User activation updated.','success')
    return redirect(url_for('admin.users'))
@bp.route('/settings',methods=['GET','POST'])
@roles_required('admin')
def settings():
    form=SettingsForm(); defaults={'low':30,'high':60,'ml_enabled':True,'llm_enabled':False,'anomaly_enabled':True}
    if form.validate_on_submit():
        if form.low.data>=form.high.data:flash('Low threshold must be lower than high threshold.','danger')
        else:
            vals={'threshold_low':form.low.data,'threshold_high':form.high.data,'ml_enabled':str(form.ml_enabled.data).lower(),'llm_enabled':str(form.llm_enabled.data).lower(),'anomaly_enabled':str(form.anomaly_enabled.data).lower()}
            for k,v in vals.items():
                row=Setting.query.get(k) or Setting(key=k,value=str(v)); row.value=str(v); db.session.add(row)
            db.session.commit(); flash('AI settings saved.','success'); return redirect(url_for('admin.settings'))
    form.low.data=int(Setting.query.get('threshold_low').value) if Setting.query.get('threshold_low') else 30; form.high.data=int(Setting.query.get('threshold_high').value) if Setting.query.get('threshold_high') else 60
    for field,key,default in [('ml_enabled','ml_enabled',True),('llm_enabled','llm_enabled',False),('anomaly_enabled','anomaly_enabled',True)]:getattr(form,field).data=(Setting.query.get(key).value=='true') if Setting.query.get(key) else default
    return render_template('settings.html',form=form)
@bp.route('/model-card')
@roles_required('admin')
def model_card():
    try:
        with open('models/metadata.json') as f:meta=json.load(f)
    except Exception:meta={}
    return render_template('model_card.html',meta=meta)
@bp.route('/suppliers/<int:supplier_id>/delete',methods=['POST'])
@roles_required('admin')
def delete_supplier(supplier_id):
    s=Supplier.query.get_or_404(supplier_id); db.session.delete(s); db.session.commit(); flash('Supplier deleted.','success'); return redirect(url_for('dashboard.index'))
