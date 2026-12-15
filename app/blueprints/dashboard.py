import csv, io
from flask import Blueprint, render_template, request, Response
from flask_login import login_required
from ..models import Supplier, Assessment, Document
from ..ai.nl_search import parse_query, validate_filters
bp=Blueprint('dashboard',__name__)

def filtered_suppliers(args):
    q=Supplier.query
    search=args.get('q','').strip()
    if search:q=q.filter(db_or(Supplier.name.ilike(f'%{search}%'),Supplier.registration_number.ilike(f'%{search}%')))
    for key,col in [('category',Supplier.category),('city',Supplier.city),('state',Supplier.state),('status',Supplier.status)]:
        if args.get(key):q=q.filter(col==args[key])
    rows=q.all(); risk=args.get('risk_level')
    if risk:rows=[s for s in rows if s.risk_level==risk]
    return rows

def db_or(*conditions):
    from sqlalchemy import or_
    return or_(*conditions)
@bp.route('/')
@login_required
def index():
    rows=Supplier.query.all(); stats={'total':len(rows),'approved':sum(s.status=='Approved' for s in rows),'pending':sum(s.status=='Pending' for s in rows),'high':sum(s.risk_level=='High' for s in rows)}
    risks={x:sum(s.risk_level==x for s in rows) for x in ['Low','Medium','High']}; statuses={x:sum(s.status==x for s in rows) for x in ['Pending','Approved','Rejected','Documents Requested']}; categories={x:sum(s.category==x for s in rows) for x in ['Raw Materials','Spare Parts','Electronic Components','Logistics','Other']}
    recent=sorted([s for s in rows if s.risk_level=='High'],key=lambda s:s.created_at,reverse=True)[:5]
    deteriorating=[]
    from ..ai.trend import predict_trend
    for s in rows:
        t=predict_trend([a.final_score for a in s.assessments])
        if t['trend']=='Deteriorating':deteriorating.append((s,t))
    page=max(1,request.args.get('page',1,type=int)); filtered=filtered_suppliers(request.args); sort=request.args.get('sort','name');
    if sort=='risk':filtered.sort(key=lambda s:s.risk_score,reverse=True)
    elif sort=='status':filtered.sort(key=lambda s:s.status)
    else:filtered.sort(key=lambda s:s.name.lower())
    total=len(filtered); page_rows=filtered[(page-1)*10:page*10]
    return render_template('dashboard.html',stats=stats,risks=risks,statuses=statuses,categories=categories,recent=recent,deteriorating=deteriorating,suppliers=page_rows,page=page,pages=max(1,(total+9)//10),total=total,args=request.args)
@bp.route('/export.csv')
@login_required
def export_csv():
    rows=filtered_suppliers(request.args); out=io.StringIO(); w=csv.writer(out); w.writerow(['Name','Registration','Category','City','State','Status','Risk','Score'])
    for s in rows:w.writerow([s.name,s.registration_number,s.category,s.city,s.state,s.status,s.risk_level,s.risk_score])
    return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=suppliers.csv'})
