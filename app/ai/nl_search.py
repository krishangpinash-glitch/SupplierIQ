import re

def parse_query(query):
    q=query.lower(); f={}
    risk={'high risk':'High','high-risk':'High','medium risk':'Medium','low risk':'Low'}
    status={'pending':'Pending','approved':'Approved','rejected':'Rejected','documents requested':'Documents Requested'}
    categories={'raw materials':'Raw Materials','raw material':'Raw Materials','spare parts':'Spare Parts','electronic':'Electronic Components','electronics':'Electronic Components','logistics':'Logistics'}
    for phrase,val in risk.items():
        if phrase in q:f['risk_level']=val;break
    for phrase,val in status.items():
        if phrase in q:f['status']=val;break
    for phrase,val in categories.items():
        if phrase in q:f['category']=val;break
    loc=re.search(r'\bin\s+([a-z][a-z .-]{1,35})',q)
    if loc:
        candidate=loc.group(1).strip()
        candidate=re.split(r'\b(with|and|having|suppliers?)\b',candidate)[0].strip()
        if candidate and candidate not in ('high risk','low risk','medium risk'):f['city']=candidate.title()
    if 'expired' in q and ('cert' in q or 'certificate' in q):f['expired_certificates']=True
    if 'complaint' in q:f['complaints']=True
    return f

def validate_filters(filters):
    allowed={'risk_level':{'Low','Medium','High'},'status':{'Pending','Approved','Rejected','Documents Requested'},'category':{'Raw Materials','Spare Parts','Electronic Components','Logistics','Other'},'city':None,'expired_certificates':{True},'complaints':{True}}
    return {k:v for k,v in filters.items() if k in allowed and (allowed[k] is None or v in allowed[k])}
