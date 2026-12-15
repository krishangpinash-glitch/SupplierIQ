import pytest
class TestConfig:
    TESTING=True; SECRET_KEY='test-secret'; SQLALCHEMY_DATABASE_URI='sqlite://'; WTF_CSRF_ENABLED=False; LOGIN_DISABLED=False
@pytest.fixture
def app():
    from app import create_app
    from app.extensions import db
    from app.models import User
    app=create_app(TestConfig)
    with app.app_context():
        db.drop_all();db.create_all();u=User(username='admin',role='admin');u.set_password('password123');db.session.add(u);m=User(username='manager',role='procurement_manager');m.set_password('password123');db.session.add(m);db.session.commit();yield app;db.session.remove();db.drop_all()
@pytest.fixture
def client(app):return app.test_client()
