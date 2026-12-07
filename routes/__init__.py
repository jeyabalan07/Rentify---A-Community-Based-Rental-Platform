from .auth_routes import auth_bp
from .item_routes import items_bp
from .search_routes import search_bp
from .chat_routes import chat_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(items_bp, url_prefix='/items')
    app.register_blueprint(search_bp, url_prefix='')
    app.register_blueprint(chat_bp, url_prefix='/chat')
