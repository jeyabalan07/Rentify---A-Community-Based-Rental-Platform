import os
from pathlib import Path

from flask import Flask, request, redirect, url_for
from config import Config
from extensions import db, login_manager
from models import User


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure directories exist
    os.makedirs(Config.DATABASE_DIR, exist_ok=True)
    os.makedirs(Config.UPLOAD_DIR, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access the site.'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.before_request
    def require_login():
        from flask_login import current_user
        if current_user.is_authenticated:
            return None
        if request.endpoint and request.endpoint in ('auth.login', 'auth.register', 'static'):
            return None
        return redirect(url_for('auth.login', next=request.url))

    with app.app_context():
        db.create_all()

    from routes import register_blueprints
    register_blueprints(app)

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
