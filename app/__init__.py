from flask import Flask, render_template
from config import Config
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
import re
from markupsafe import Markup
import os

db = SQLAlchemy()
migrate = Migrate()
login = LoginManager()
login.login_view = 'main.login'
login.login_message = 'Por favor, inicie sesión para acceder a esta página.'
login.login_message_category = 'info'

def nl2br_filter(s):
    """Convierte saltos de línea en etiquetas <br>"""
    if s is None:
        return ""
    return Markup(re.sub(r'\r\n|\r|\n', '<br>\n', str(s)))

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Crear directorio de uploads si no existe
    upload_dir = app.config['UPLOAD_FOLDER']
    if not os.path.exists(upload_dir):
        try:
            os.makedirs(upload_dir)
            print(f"Directorio de uploads creado: {upload_dir}")
        except OSError as e:
            print(f"Error creando directorio de uploads: {e}")

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    login.init_app(app)

    # Registrar filtros de Jinja2
    app.jinja_env.filters['nl2br'] = nl2br_filter

    # User loader para Flask-Login
    @login.user_loader
    def load_user(user_id):
        from app.models import User
        try:
            return User.query.get(int(user_id))
        except (ValueError, TypeError):
            return None

    # Registrar blueprints
    from app.routes import bp as main_blueprint
    app.register_blueprint(main_blueprint)

    # Context processor para variables globales en templates
    @app.context_processor
    def utility_processor():
        return {
            'len': len,
        }

    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500

    return app