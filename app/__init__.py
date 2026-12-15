def create_app(config_class=None):
    from flask import Flask, redirect, url_for, request
    from flask_login import current_user, logout_user
    from .config import Config
    from .extensions import db, login_manager, csrf
    app=Flask(__name__, instance_relative_config=True); app.config.from_object(config_class or Config)
    db.init_app(app); login_manager.init_app(app); csrf.init_app(app)
    from .blueprints.auth import bp as auth_bp
    from .blueprints.dashboard import bp as dashboard_bp
    from .blueprints.suppliers import bp as suppliers_bp
    from .blueprints.admin import bp as admin_bp
    from .blueprints.ai_api import bp as ai_bp
    from .blueprints.knowledge import bp as knowledge_bp
    app.register_blueprint(auth_bp); app.register_blueprint(dashboard_bp); app.register_blueprint(suppliers_bp); app.register_blueprint(admin_bp); app.register_blueprint(ai_bp); app.register_blueprint(knowledge_bp)
    @app.before_request
    def enforce_auth_and_timeout():
        if request.endpoint in ('auth.login','static') or request.endpoint is None:return
        if not current_user.is_authenticated:return login_manager.unauthorized()
        from datetime import datetime
        from flask import session
        now=datetime.utcnow().timestamp(); last=session.get('last_seen',now)
        if now-last>app.permanent_session_lifetime.total_seconds(): logout_user(); session.clear(); return redirect(url_for('auth.login'))
        session['last_seen']=now; session.permanent=True
    @app.context_processor
    def inject_globals():
        from .models import Setting
        def setting(key,default):
            row=Setting.query.get(key); return row.value if row else default
        return {'setting':setting}
    with app.app_context():
        db.create_all()
        try:
            from .ai.train import load_model
            load_model()
        except Exception as exc: app.logger.warning('Model unavailable; rule engine remains active: %s',exc)
    return app
