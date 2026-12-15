from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db, login_manager

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default='procurement_manager')
    active = db.Column(db.Boolean, default=True, nullable=False)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)
    @property
    def is_active(self): return self.active

@login_manager.user_loader
def load_user(user_id): return db.session.get(User, int(user_id))

class Supplier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    contact_person = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    registration_number = db.Column(db.String(80), unique=True, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100), nullable=False)
    years_in_business = db.Column(db.Integer, default=5)
    status = db.Column(db.String(30), default='Pending', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    assessments = db.relationship('Assessment', backref='supplier', cascade='all, delete-orphan', order_by='Assessment.created_at')
    documents = db.relationship('Document', backref='supplier', cascade='all, delete-orphan')
    @property
    def latest_assessment(self): return self.assessments[-1] if self.assessments else None
    @property
    def risk_level(self): return self.latest_assessment.risk_level if self.latest_assessment else 'Unassessed'
    @property
    def risk_score(self): return self.latest_assessment.final_score if self.latest_assessment else 0

class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.id'), nullable=False)
    document_type = db.Column(db.String(60), nullable=False)
    submitted = db.Column(db.Boolean, default=False)
    certificate_number = db.Column(db.String(100))
    expiry_date = db.Column(db.Date)
    @property
    def valid(self): return bool(self.submitted and (not self.expiry_date or self.expiry_date >= date.today()))

class Assessment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.id'), nullable=False)
    assessor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    on_time_delivery_pct = db.Column(db.Float, nullable=False)
    quality_rating = db.Column(db.Integer, nullable=False)
    complaint_count = db.Column(db.Integer, nullable=False)
    financial_stability = db.Column(db.Integer, nullable=False)
    compliance_status = db.Column(db.String(30), nullable=False)
    rule_score = db.Column(db.Float, default=0)
    ml_score = db.Column(db.Float, default=0)
    final_score = db.Column(db.Float, default=0)
    risk_level = db.Column(db.String(20), default='Low')
    confidence = db.Column(db.Float, default=0)
    model_version = db.Column(db.String(40), default='rule-only')
    explanation_json = db.Column(db.Text, default='{}')
    anomaly_json = db.Column(db.Text, default='{}')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(60), nullable=False)
    comment = db.Column(db.Text, nullable=False)
    details = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User')

class Setting(db.Model):
    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.String(300), nullable=False)

class KnowledgeSource(db.Model):
    """A policy, procedure, or supplier evidence file indexed for RAG."""
    id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.id'), nullable=True, index=True)
    title = db.Column(db.String(180), nullable=False)
    filename = db.Column(db.String(240), nullable=False)
    content_type = db.Column(db.String(100), default='text/plain')
    content_hash = db.Column(db.String(64), nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_builtin = db.Column(db.Boolean, default=False, nullable=False)
    chunks = db.relationship('KnowledgeChunk', backref='source', cascade='all, delete-orphan', order_by='KnowledgeChunk.chunk_index')
    supplier = db.relationship('Supplier', backref=db.backref('knowledge_sources', cascade='all, delete-orphan'))
    creator = db.relationship('User')


class KnowledgeChunk(db.Model):
    """Text chunk stored for local semantic retrieval."""
    id = db.Column(db.Integer, primary_key=True)
    source_id = db.Column(db.Integer, db.ForeignKey('knowledge_source.id'), nullable=False, index=True)
    chunk_index = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
