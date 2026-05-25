# -*- coding: utf-8 -*-
"""Flask application entry point."""
import os
from flask import Flask

from config import config_map
from extensions import db, login_manager


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV') or 'default'
    config = config_map.get(config_name, config_map['default'])

    app = Flask(__name__)
    app.config.from_object(config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录'

    from models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.fruit import fruit_bp
    from routes.recognition import recognition_bp
    from routes.stats import stats_bp
    from routes.shop import shop_bp
    from routes.wordcloud_bp import wordcloud_bp
    from routes.dashboard import dashboard_bp

    app.register_blueprint(auth_bp, url_prefix='')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(fruit_bp, url_prefix='/fruit')
    app.register_blueprint(recognition_bp, url_prefix='/recognition')
    app.register_blueprint(stats_bp, url_prefix='/statistics')
    app.register_blueprint(shop_bp, url_prefix='/shop')
    app.register_blueprint(wordcloud_bp, url_prefix='/wordcloud')
    app.register_blueprint(dashboard_bp, url_prefix='')

    @app.route('/health')
    def health():
        return {'status': 'ok'}

    return app


app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
