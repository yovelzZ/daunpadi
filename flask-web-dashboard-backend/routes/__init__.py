"""
Routes initialization
"""
from flask import Blueprint

# API routes for Flutter app
api_auth_bp = Blueprint('api_auth', __name__, url_prefix='/api/auth')
api_history_bp = Blueprint('api_history', __name__, url_prefix='/api/history')
api_upload_bp = Blueprint('api_upload', __name__, url_prefix='/api/upload')

# Admin web routes
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

from . import api_routes
from . import admin_routes
from .dataset_routes import dataset_bp
