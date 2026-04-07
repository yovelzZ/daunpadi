"""
DaunPadi - Flask Web Dashboard + Backend API
Aplikasi gabungan untuk admin dashboard dan API backend Flutter
"""

import os
import click
import pytz
from flask import Flask, redirect, url_for, send_from_directory
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_cors import CORS
from datetime import datetime, timedelta

# Jakarta timezone
JAKARTA_TZ = pytz.timezone('Asia/Jakarta')

from config import config
from models import db
from models.user import User, Admin
from models.history import ClassificationHistory
from models.training import TrainingSession


def create_app(config_name=None):
    """Factory function untuk membuat Flask app instance"""
    
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    jwt = JWTManager(app)
    Migrate(app, db)
    
    # JWT error handlers for API
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return {'error': 'Token sudah kadaluarsa'}, 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return {'error': 'Token tidak valid'}, 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return {'error': 'Token tidak ditemukan'}, 401
    
    # Enable CORS for API routes (Flutter app)
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # Create directories if not exist
    os.makedirs(app.config.get('UPLOAD_FOLDER', 'uploads'), exist_ok=True)
    os.makedirs(app.config.get('TRAINING_OUTPUT_FOLDER', 'models_output'), exist_ok=True)
    
    # Register blueprints
    from routes import api_auth_bp, api_history_bp, api_upload_bp, admin_bp, dataset_bp
    
    app.register_blueprint(api_auth_bp)
    app.register_blueprint(api_history_bp)
    app.register_blueprint(api_upload_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(dataset_bp)
    
    # Root redirect
    @app.route('/')
    def index():
        return redirect(url_for('admin.login'))
    
    # Serve uploaded files
    @app.route('/uploads/<path:filename>')
    def serve_upload(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    
    # Serve model files
    @app.route('/models/<path:filename>')
    def serve_model(filename):
        return send_from_directory(app.config['TRAINING_OUTPUT_FOLDER'], filename)
    
    # Health check endpoint
    @app.route('/health')
    def health():
        return {'status': 'ok', 'timestamp': datetime.utcnow().isoformat()}
    
    # API health check endpoint (for Flutter app)
    @app.route('/api/health')
    def api_health():
        return {'status': 'ok', 'message': 'API is running', 'timestamp': datetime.utcnow().isoformat()}
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return {'error': 'Not found'}, 404
    
    @app.errorhandler(500)
    def server_error(e):
        return {'error': 'Internal server error'}, 500
    
    # Context processor for templates
    @app.context_processor
    def utility_processor():
        return {
            'now': datetime.now(JAKARTA_TZ)
        }
    
    # Custom Jinja filter for Jakarta timezone
    @app.template_filter('jakarta_time')
    def jakarta_time_filter(dt):
        """Convert datetime to Jakarta timezone."""
        if dt is None:
            return ''
        if dt.tzinfo is None:
            dt = pytz.utc.localize(dt)
        return dt.astimezone(JAKARTA_TZ).strftime('%d %b %Y %H:%M WIB')
    
    @app.template_filter('jakarta_date')
    def jakarta_date_filter(dt):
        """Convert datetime to Jakarta timezone (date only)."""
        if dt is None:
            return ''
        if dt.tzinfo is None:
            dt = pytz.utc.localize(dt)
        return dt.astimezone(JAKARTA_TZ).strftime('%d %b %Y')
    
    # Custom Jinja filter for fixing image URLs
    @app.template_filter('fix_image_url')
    def fix_image_url(url):
        """Extract relative path from full URL for local image display."""
        if not url:
            return url
        # If it's a full URL containing /api/upload/images/, extract the relative path
        if '/api/upload/images/' in url:
            return '/api/upload/images/' + url.split('/api/upload/images/')[-1]
        return url
    
    # CLI commands
    @app.cli.command('init-db')
    def init_db():
        """Initialize database tables"""
        db.create_all()
        click.echo('Database tables created!')
    
    @app.cli.command('create-admin')
    @click.option('--email', prompt=True, help='Admin email')
    @click.option('--password', prompt=True, hide_input=True, confirmation_prompt=True, help='Admin password')
    @click.option('--name', prompt='Full name', default='Administrator', help='Admin full name')
    def create_admin(email, password, name):
        """Create a new admin user"""
        existing = Admin.query.filter_by(email=email).first()
        if existing:
            click.echo(f'Admin with email {email} already exists!')
            return
        
        admin = Admin(
            email=email,
            full_name=name
        )
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f'Admin {email} created successfully!')
    
    @app.cli.command('seed-admin')
    def seed_admin():
        """Create default admin if not exists"""
        if Admin.query.first() is None:
            admin = Admin(
                email='admin@daunpadi.com',
                full_name='Administrator'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            click.echo('Default admin created: admin@daunpadi.com / admin123')
        else:
            click.echo('Admin already exists, skipping seed')
    
    return app


# Create app for running directly
app = create_app()


def initialize_app():
    """Initialize app: create tables and default admin"""
    with app.app_context():
        # Create tables
        db.create_all()
        
        # Create default admin if none exists
        if Admin.query.first() is None:
            admin = Admin(
                email='admin@daunpadi.com',
                full_name='Administrator'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print('✓ Default admin created: admin@daunpadi.com / admin123')
        else:
            print('✓ Admin already exists')
        
        print('✓ Database initialized')


if __name__ == '__main__':
    # Initialize database and admin
    initialize_app()
    
    # Run server
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
