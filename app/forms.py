import re
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField, FloatField, IntegerField, BooleanField, DateField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, ValidationError

class LoginForm(FlaskForm):
    username=StringField('Username',validators=[DataRequired()]); password=PasswordField('Password',validators=[DataRequired()]); submit=SubmitField('Sign in')
class SupplierForm(FlaskForm):
    name=StringField('Supplier name',validators=[DataRequired(),Length(max=160)]); contact_person=StringField('Contact person',validators=[DataRequired()]); email=StringField('Email',validators=[DataRequired(),Email()]); phone=StringField('Phone',validators=[DataRequired(),Length(min=10,max=15)]); registration_number=StringField('Registration number',validators=[DataRequired()]); category=SelectField('Category',choices=[(x,x) for x in ['Raw Materials','Spare Parts','Electronic Components','Logistics','Other']]); city=StringField('City',validators=[DataRequired()]); state=StringField('State',validators=[DataRequired()]); years_in_business=IntegerField('Years in business',default=5,validators=[NumberRange(min=0,max=200)]); submit=SubmitField('Save supplier')
    def validate_phone(self,field):
        if not re.fullmatch(r'[+0-9 ()-]{10,15}',field.data or ''): raise ValidationError('Enter a valid phone number.')
class AssessmentForm(FlaskForm):
    on_time_delivery_pct=FloatField('On-time delivery %',validators=[DataRequired(),NumberRange(min=0,max=100)]); quality_rating=IntegerField('Quality rating (1-5)',validators=[DataRequired(),NumberRange(min=1,max=5)]); complaint_count=IntegerField('Quality complaints',validators=[DataRequired(),NumberRange(min=0,max=10000)]); financial_stability=IntegerField('Financial stability (1-5)',validators=[DataRequired(),NumberRange(min=1,max=5)]); compliance_status=SelectField('Compliance',choices=[(x,x) for x in ['Compliant','Partially Compliant','Non-Compliant']]); submit=SubmitField('Run assessment')
class DecisionForm(FlaskForm):
    action=SelectField('Decision',choices=[('Approved','Approve'),('Rejected','Reject'),('Documents Requested','Request documents')]); comment=TextAreaField('Mandatory comment',validators=[DataRequired(),Length(min=3,max=1000)]); submit=SubmitField('Save decision')
class UserForm(FlaskForm):
    username=StringField('Username',validators=[DataRequired()]); password=PasswordField('Temporary password',validators=[DataRequired(),Length(min=8)]); submit=SubmitField('Create manager')
class SettingsForm(FlaskForm):
    low= IntegerField('Low risk upper bound',validators=[NumberRange(min=1,max=99)]); high=IntegerField('High risk lower bound',validators=[NumberRange(min=2,max=100)]); ml_enabled=BooleanField('Enable ML blend'); llm_enabled=BooleanField('Enable LLM summaries'); anomaly_enabled=BooleanField('Enable anomaly detection'); submit=SubmitField('Save settings')
