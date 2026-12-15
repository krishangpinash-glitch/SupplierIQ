from app.models import Supplier,User
from app.extensions import db

def login(client,user='manager'):
 return client.post('/login',data={'username':user,'password':'password123'},follow_redirects=True)
def test_login_success(client):assert login(client).status_code==200
def test_login_failure(client):assert b'Invalid credentials' in client.post('/login',data={'username':'manager','password':'bad'},follow_redirects=True).data
def test_dashboard_requires_login(client):assert client.get('/').status_code==302
def test_admin_route_forbidden_to_manager(client):
 login(client);assert client.get('/admin/users').status_code==403
def test_model_card_admin_only(client):
 login(client);assert client.get('/admin/model-card').status_code==403
def test_retrain_admin_only(client):
 login(client);assert client.post('/api/retrain').status_code==403
def test_assistant_authenticated(client):
 login(client);r=client.post('/api/assistant',json={'query':'high risk logistics'});assert r.status_code==200 and r.json['filters']['risk_level']=='High'
def test_model_card_admin(client):
 login(client,'admin');assert client.get('/admin/model-card').status_code==200
def test_retrain_admin(client):
 login(client,'admin');assert client.post('/api/retrain').status_code==200
def test_supplier_registration(client,app):
 login(client);r=client.post('/suppliers/new',data={'name':'Demo Supplier','contact_person':'Jane','email':'jane@example.com','phone':'9876543210','registration_number':'REG-1','category':'Raw Materials','city':'Pune','state':'Maharashtra','years_in_business':4,'submit':'Save supplier'},follow_redirects=True);assert b'Demo Supplier' in r.data
