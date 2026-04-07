"""
API Routes for Flutter Mobile App
"""
import os
from flask import request, jsonify, current_app, send_from_directory
from flask_jwt_extended import (
    create_access_token, 
    create_refresh_token,
    jwt_required, 
    get_jwt_identity
)
from werkzeug.utils import secure_filename
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from . import api_auth_bp, api_history_bp, api_upload_bp
from models import db, User, ClassificationHistory
import uuid


# ============== AUTH ROUTES ==============

@api_auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        full_name = data.get('full_name', '').strip()
        
        if not email or not password:
            return jsonify({'error': 'Email dan password harus diisi'}), 400
        
        if len(password) < 6:
            return jsonify({'error': 'Password minimal 6 karakter'}), 400
        
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return jsonify({'error': 'Email sudah terdaftar'}), 409
        
        user = User(email=email, full_name=full_name or email.split('@')[0])
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))
        
        return jsonify({
            'message': 'Akun berhasil dibuat!',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_auth_bp.route('/login', methods=['POST'])
def login():
    """Login user."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        
        if not email or not password:
            return jsonify({'error': 'Email dan password harus diisi'}), 400
        
        user = User.query.filter_by(email=email).first()
        
        if not user or not user.check_password(password):
            return jsonify({'error': 'Email atau password salah'}), 401
        
        if not user.is_active:
            return jsonify({'error': 'Akun Anda telah dinonaktifkan'}), 403
        
        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))
        
        return jsonify({
            'message': 'Login berhasil!',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_auth_bp.route('/google', methods=['POST'])
def google_signin():
    """Sign in with Google."""
    try:
        data = request.get_json()
        token = data.get('id_token')
        
        if not token:
            return jsonify({'error': 'Token tidak ditemukan'}), 400
        
        google_client_id = current_app.config.get('GOOGLE_CLIENT_ID')
        
        try:
            idinfo = id_token.verify_oauth2_token(
                token, 
                google_requests.Request(), 
                google_client_id
            )
            
            email = idinfo.get('email', '').lower()
            name = idinfo.get('name', '')
            picture = idinfo.get('picture', '')
            
        except ValueError:
            return jsonify({'error': 'Token Google tidak valid'}), 401
        
        user = User.query.filter_by(email=email).first()
        
        if not user:
            user = User(
                email=email,
                full_name=name,
                avatar_url=picture,
                is_google_user=True
            )
            user.set_password(str(uuid.uuid4()))
            db.session.add(user)
            db.session.commit()
        else:
            if picture and not user.avatar_url:
                user.avatar_url = picture
            if name and not user.full_name:
                user.full_name = name
            db.session.commit()
        
        if not user.is_active:
            return jsonify({'error': 'Akun Anda telah dinonaktifkan'}), 403
        
        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))
        
        return jsonify({
            'message': 'Login dengan Google berhasil!',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token."""
    try:
        current_user_id = get_jwt_identity()
        access_token = create_access_token(identity=current_user_id)
        
        return jsonify({
            'access_token': access_token
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user profile."""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User tidak ditemukan'}), 404
        
        return jsonify({
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_auth_bp.route('/update-profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile."""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User tidak ditemukan'}), 404
        
        data = request.get_json()
        
        if 'full_name' in data:
            user.full_name = data['full_name']
        
        if 'avatar_url' in data:
            user.avatar_url = data['avatar_url']
        
        db.session.commit()
        
        return jsonify({
            'message': 'Profil berhasil diperbarui',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_auth_bp.route('/change-password', methods=['PUT'])
@jwt_required()
def change_password():
    """Change user password."""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User tidak ditemukan'}), 404
        
        if user.is_google_user:
            return jsonify({'error': 'User Google tidak dapat mengubah password'}), 400
        
        data = request.get_json()
        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')
        
        if not old_password or not new_password:
            return jsonify({'error': 'Password lama dan baru harus diisi'}), 400
        
        if not user.check_password(old_password):
            return jsonify({'error': 'Password lama salah'}), 401
        
        if len(new_password) < 6:
            return jsonify({'error': 'Password baru minimal 6 karakter'}), 400
        
        user.set_password(new_password)
        db.session.commit()
        
        return jsonify({
            'message': 'Password berhasil diubah'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


# ============== HISTORY ROUTES ==============

@api_history_bp.route('', methods=['GET'])
@jwt_required()
def get_history():
    """Get user's classification history."""
    try:
        current_user_id = int(get_jwt_identity())
        limit = request.args.get('limit', 50, type=int)
        
        histories = ClassificationHistory.query.filter_by(
            user_id=current_user_id
        ).order_by(
            ClassificationHistory.created_at.desc()
        ).limit(limit).all()
        
        return jsonify({
            'histories': [h.to_dict() for h in histories]
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_history_bp.route('', methods=['POST'])
@jwt_required()
def create_history():
    """Create new classification history."""
    try:
        current_user_id = int(get_jwt_identity())
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        disease_label = data.get('disease_label')
        confidence = data.get('confidence')
        image_url = data.get('image_url')
        all_probabilities = data.get('all_probabilities', {})
        
        if not disease_label or confidence is None:
            return jsonify({'error': 'disease_label dan confidence harus diisi'}), 400
        
        history = ClassificationHistory(
            user_id=current_user_id,
            disease_label=disease_label,
            confidence=confidence,
            image_url=image_url
        )
        history.set_probabilities(all_probabilities)
        
        db.session.add(history)
        db.session.commit()
        
        return jsonify({
            'message': 'History berhasil disimpan',
            'history': history.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_history_bp.route('/<int:history_id>', methods=['GET'])
@jwt_required()
def get_history_detail(history_id):
    """Get single history detail."""
    try:
        current_user_id = int(get_jwt_identity())
        
        history = ClassificationHistory.query.filter_by(
            id=history_id,
            user_id=current_user_id
        ).first()
        
        if not history:
            return jsonify({'error': 'History tidak ditemukan'}), 404
        
        return jsonify({
            'history': history.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_history_bp.route('/<int:history_id>', methods=['DELETE'])
@jwt_required()
def delete_history(history_id):
    """Delete single history."""
    try:
        current_user_id = int(get_jwt_identity())
        
        history = ClassificationHistory.query.filter_by(
            id=history_id,
            user_id=current_user_id
        ).first()
        
        if not history:
            return jsonify({'error': 'History tidak ditemukan'}), 404
        
        if history.image_url:
            _delete_image_file(history.image_url)
        
        db.session.delete(history)
        db.session.commit()
        
        return jsonify({
            'message': 'History berhasil dihapus'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_history_bp.route('/clear', methods=['DELETE'])
@jwt_required()
def clear_all_history():
    """Clear all user's history."""
    try:
        current_user_id = int(get_jwt_identity())
        
        histories = ClassificationHistory.query.filter_by(
            user_id=current_user_id
        ).all()
        
        for history in histories:
            if history.image_url:
                _delete_image_file(history.image_url)
        
        deleted_count = len(histories)
        for history in histories:
            db.session.delete(history)
        
        db.session.commit()
        
        return jsonify({
            'message': f'{deleted_count} history berhasil dihapus'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


def _delete_image_file(image_url):
    """Delete image file from uploads folder."""
    try:
        if image_url and '/images/' in image_url:
            filename = image_url.split('/images/')[-1]
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            if os.path.exists(filepath):
                os.remove(filepath)
    except Exception:
        pass


# ============== UPLOAD ROUTES ==============

def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


@api_upload_bp.route('/image', methods=['POST'])
@jwt_required()
def upload_image():
    """Upload an image."""
    try:
        # Support both 'image' (Flutter) and 'file' (web) keys
        if 'image' in request.files:
            file = request.files['image']
        elif 'file' in request.files:
            file = request.files['file']
        else:
            return jsonify({'error': 'File tidak ditemukan'}), 400
        
        if file.filename == '':
            return jsonify({'error': 'Tidak ada file yang dipilih'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Tipe file tidak diizinkan'}), 400
        
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        
        file.save(filepath)
        
        image_url = f"/api/upload/images/{filename}"
        
        return jsonify({
            'message': 'File berhasil diupload',
            'image_url': image_url,
            'filename': filename
        }), 201
        
    except Exception as e:
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_upload_bp.route('/images/<filename>', methods=['GET'])
def serve_image(filename):
    """Serve uploaded image."""
    try:
        return send_from_directory(
            current_app.config['UPLOAD_FOLDER'],
            filename
        )
    except Exception as e:
        return jsonify({'error': 'File tidak ditemukan'}), 404


# ============== CLASSIFICATION ROUTES ==============

# Global model variable for caching
_model = None
_model_path = None

def get_model():
    """Load and cache the model."""
    global _model, _model_path
    
    current_model_path = current_app.config.get('MODEL_PATH')
    
    # Check if we need to load/reload the model
    if _model is None or _model_path != current_model_path:
        import tensorflow as tf
        
        # First try training_outputs folder for latest trained model
        training_output = current_app.config.get('TRAINING_OUTPUT_FOLDER')
        if training_output:
            # Find the latest .keras file in training_outputs
            try:
                keras_files = [f for f in os.listdir(training_output) if f.endswith('.keras')]
                if keras_files:
                    keras_files.sort(reverse=True)  # Latest first
                    model_path = os.path.join(training_output, keras_files[0])
                    _model = tf.keras.models.load_model(model_path)
                    _model_path = model_path
                    return _model
            except Exception:
                pass
        
        # Fallback to configured MODEL_PATH
        if current_model_path and os.path.exists(current_model_path):
            _model = tf.keras.models.load_model(current_model_path)
            _model_path = current_model_path
        else:
            raise FileNotFoundError(f"Model file not found at {current_model_path}")
    
    return _model


def preprocess_image(image_path):
    """Preprocess image for model inference."""
    import tensorflow as tf
    
    img = tf.keras.preprocessing.image.load_img(
        image_path, 
        target_size=(224, 224)
    )
    img_array = tf.keras.preprocessing.image.img_to_array(img)
    img_array = img_array / 255.0
    img_array = tf.expand_dims(img_array, 0)
    
    return img_array


@api_upload_bp.route('/classify', methods=['POST'])
@jwt_required()
def classify_image():
    """Classify a rice leaf disease from uploaded image."""
    try:
        # Support both 'image' (Flutter) and 'file' (web) keys
        if 'image' in request.files:
            file = request.files['image']
        elif 'file' in request.files:
            file = request.files['file']
        else:
            return jsonify({'error': 'File tidak ditemukan'}), 400
        
        if file.filename == '':
            return jsonify({'error': 'Tidak ada file yang dipilih'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Tipe file tidak diizinkan'}), 400
        
        # Save the file temporarily
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        
        file.save(filepath)
        
        try:
            # Load model and classify
            model = get_model()
            img_array = preprocess_image(filepath)
            
            predictions = model.predict(img_array)
            predicted_class_idx = int(predictions[0].argmax())
            confidence = float(predictions[0][predicted_class_idx])
            
            class_names = current_app.config.get('CLASS_NAMES', ['blast', 'blight', 'tungro'])
            disease_label = class_names[predicted_class_idx]
            
            # Build all probabilities
            all_probabilities = {
                class_names[i]: float(predictions[0][i])
                for i in range(len(class_names))
            }
            
            image_url = f"/api/upload/images/{filename}"
            
            return jsonify({
                'disease_label': disease_label,
                'confidence': confidence,
                'all_probabilities': all_probabilities,
                'image_url': image_url
            }), 200
            
        except FileNotFoundError as e:
            os.remove(filepath)
            return jsonify({'error': 'Model belum tersedia. Silakan training model terlebih dahulu.'}), 503
            
        except Exception as e:
            os.remove(filepath)
            raise e
        
    except Exception as e:
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500


@api_upload_bp.route('/classify-url', methods=['POST'])
@jwt_required()
def classify_image_url():
    """Classify a rice leaf disease from image URL."""
    try:
        data = request.get_json()
        image_url = data.get('image_url', '')
        
        if not image_url:
            return jsonify({'error': 'Image URL tidak ditemukan'}), 400
        
        # If it's our own uploaded image
        if '/api/upload/images/' in image_url:
            filename = image_url.split('/api/upload/images/')[-1]
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            
            if not os.path.exists(filepath):
                return jsonify({'error': 'File tidak ditemukan'}), 404
            
            try:
                model = get_model()
                img_array = preprocess_image(filepath)
                
                predictions = model.predict(img_array)
                predicted_class_idx = int(predictions[0].argmax())
                confidence = float(predictions[0][predicted_class_idx])
                
                class_names = current_app.config.get('CLASS_NAMES', ['blast', 'blight', 'tungro'])
                disease_label = class_names[predicted_class_idx]
                
                all_probabilities = {
                    class_names[i]: float(predictions[0][i])
                    for i in range(len(class_names))
                }
                
                return jsonify({
                    'disease_label': disease_label,
                    'confidence': confidence,
                    'all_probabilities': all_probabilities,
                    'image_url': image_url
                }), 200
                
            except FileNotFoundError:
                return jsonify({'error': 'Model belum tersedia. Silakan training model terlebih dahulu.'}), 503
        
        return jsonify({'error': 'URL tidak valid'}), 400
        
    except Exception as e:
        return jsonify({'error': f'Terjadi kesalahan: {str(e)}'}), 500
