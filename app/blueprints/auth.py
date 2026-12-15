from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required
from ..forms import LoginForm
from ..models import User
bp=Blueprint('auth',__name__)
@bp.route('/login',methods=['GET','POST'])
def login():
    form=LoginForm()
    if form.validate_on_submit():
        user=User.query.filter_by(username=form.username.data,active=True).first()
        if user and user.check_password(form.password.data):
            login_user(user); nxt=request.args.get('next','')
            if not nxt.startswith('/') or nxt.startswith('//'):nxt=url_for('dashboard.index')
            return redirect(nxt)
        flash('Invalid credentials or inactive account.','danger')
    return render_template('login.html',form=form)
@bp.route('/logout',methods=['POST'])
@login_required
def logout():logout_user(); flash('You have signed out.','info'); return redirect(url_for('auth.login'))
