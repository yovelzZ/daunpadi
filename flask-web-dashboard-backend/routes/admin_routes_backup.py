"""
Admin Routes for Web Dashboard
"""
import os
import json
import shutil
import time
import threading
from datetime import datetime
from functools import wraps
from flask import (
    render_template, request, redirect, url_for, 
    flash, session, jsonify, current_app
)
from . import admin_bp
from models import db, User, Admin, ClassificationHistory, TrainingSession


def admin_required(f):
    """Decorator to require admin login."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Silakan login terlebih dahulu', 'warning')
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function


# ============== AUTH ==============

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Admin login page."""
    if 'admin_id' in session:
        return redirect(url_for('admin.dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        
        admin = Admin.query.filter_by(email=email).first()
        
        if admin and admin.check_password(password):
            session['admin_id'] = admin.id
            session['admin_email'] = admin.email
            session['admin_name'] = admin.full_name or admin.email
            admin.last_login = datetime.utcnow()
            db.session.commit()
            flash('Login berhasil!', 'success')
            return redirect(url_for('admin.dashboard'))
        else:
            flash('Email atau password salah', 'error')
    
    return render_template('login.html')


@admin_bp.route('/logout')
def logout():
    """Admin logout."""
    session.clear()
    flash('Anda telah logout', 'info')
    return redirect(url_for('admin.login'))


# ============== DASHBOARD ==============

@admin_bp.route('/')
@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Admin dashboard."""
    # Stats
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    total_classifications = ClassificationHistory.query.count()
    total_trainings = TrainingSession.query.count()
    
    # Recent classifications
    recent_classifications = ClassificationHistory.query.order_by(
        ClassificationHistory.created_at.desc()
    ).limit(10).all()
    
    # Classification by disease
    disease_stats_raw = db.session.query(
        ClassificationHistory.disease_label,
        db.func.count(ClassificationHistory.id)
    ).group_by(ClassificationHistory.disease_label).all()
    
    # Convert to JSON-serializable format
    disease_stats = [{'label': row[0], 'count': row[1]} for row in disease_stats_raw]
    
    # Recent users
    recent_users = User.query.order_by(
        User.created_at.desc()
    ).limit(5).all()
    
    # Recent training sessions
    recent_trainings = TrainingSession.query.order_by(
        TrainingSession.created_at.desc()
    ).limit(5).all()
    
    return render_template('admin/dashboard.html',
        total_users=total_users,
        active_users=active_users,
        total_classifications=total_classifications,
        total_trainings=total_trainings,
        recent_classifications=recent_classifications,
        disease_stats=disease_stats,
        recent_users=recent_users,
        recent_trainings=recent_trainings
    )


# ============== USERS ==============

@admin_bp.route('/users')
@admin_required
def users():
    """Users management page."""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    search = request.args.get('search', '')
    
    query = User.query
    if search:
        query = query.filter(
            (User.email.ilike(f'%{search}%')) | 
            (User.full_name.ilike(f'%{search}%'))
        )
    
    users = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('admin/users.html', users=users, search=search)


@admin_bp.route('/users/<int:user_id>/toggle-status', methods=['POST'])
@admin_required
def toggle_user_status(user_id):
    """Toggle user active status."""
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    
    status = 'aktif' if user.is_active else 'nonaktif'
    flash(f'User {user.email} berhasil di-{status}kan', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    """Delete user."""
    user = User.query.get_or_404(user_id)
    email = user.email
    db.session.delete(user)
    db.session.commit()
    
    flash(f'User {email} berhasil dihapus', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>')
@admin_required
def user_detail(user_id):
    """User detail page."""
    user = User.query.get_or_404(user_id)
    histories = ClassificationHistory.query.filter_by(
        user_id=user_id
    ).order_by(ClassificationHistory.created_at.desc()).limit(50).all()
    
    return render_template('admin/user_detail.html', user=user, histories=histories)


# ============== TRAINING ==============

# Global training state
training_state = {
    'is_running': False,
    'session_id': None,
    'model_name': '',
    'current_epoch': 0,
    'total_epochs': 0,
    'history': [],
    'status': 'idle',
    'error': None
}


@admin_bp.route('/training')
@admin_required
def training():
    """Training page."""
    # Check dataset
    dataset_path = current_app.config.get('DATASET_ORIGINAL_PATH', '../rice_leaf_diseases')
    split_path = current_app.config.get('DATASET_SPLIT_PATH', '../splitted_dataset')
    
    classes = []
    class_counts = {}
    
    if os.path.exists(dataset_path):
        classes = [d for d in os.listdir(dataset_path) 
                   if os.path.isdir(os.path.join(dataset_path, d))]
        for cls in classes:
            cls_path = os.path.join(dataset_path, cls)
            images = [f for f in os.listdir(cls_path) 
                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            class_counts[cls] = len(images)
    
    # Check split dataset
    split_info = {}
    if os.path.exists(split_path):
        for split_name in ['train', 'val', 'test']:
            sp = os.path.join(split_path, split_name)
            if os.path.exists(sp):
                count = 0
                for cls in os.listdir(sp):
                    cls_path = os.path.join(sp, cls)
                    if os.path.isdir(cls_path):
                        count += len([f for f in os.listdir(cls_path) 
                                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))])
                split_info[split_name] = count
    
    # Training sessions
    sessions = TrainingSession.query.order_by(
        TrainingSession.created_at.desc()
    ).limit(20).all()
    
    return render_template('admin/training.html',
        classes=classes,
        class_counts=class_counts,
        split_info=split_info,
        sessions=sessions,
        training_state=training_state,
        dataset_path=dataset_path,
        split_path=split_path
    )


@admin_bp.route('/training/split', methods=['POST'])
@admin_required
def split_dataset():
    """Split dataset into train/val/test."""
    try:
        dataset_path = current_app.config.get('DATASET_ORIGINAL_PATH', '../rice_leaf_diseases')
        split_path = current_app.config.get('DATASET_SPLIT_PATH', '../splitted_dataset')
        
        train_ratio = float(request.form.get('train_ratio', 0.8))
        val_ratio = float(request.form.get('val_ratio', 0.1))
        test_ratio = 1 - train_ratio - val_ratio
        
        if not os.path.exists(dataset_path):
            flash('Dataset tidak ditemukan!', 'error')
            return redirect(url_for('admin.training'))
        
        classes = [d for d in os.listdir(dataset_path) 
                   if os.path.isdir(os.path.join(dataset_path, d))]
        
        # Clear output
        if os.path.exists(split_path):
            shutil.rmtree(split_path)
        
        # Create folders
        for folder in ['train', 'val', 'test']:
            for class_name in classes:
                os.makedirs(os.path.join(split_path, folder, class_name), exist_ok=True)
        
        total_copied = 0
        import random
        
        for class_name in classes:
            class_path = os.path.join(dataset_path, class_name)
            images = [f for f in os.listdir(class_path) 
                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            
            random.shuffle(images)
            n = len(images)
            n_train = int(n * train_ratio)
            n_val = int(n * val_ratio)
            
            train_images = images[:n_train]
            val_images = images[n_train:n_train + n_val]
            test_images = images[n_train + n_val:]
            
            for img in train_images:
                shutil.copy(os.path.join(class_path, img), 
                           os.path.join(split_path, 'train', class_name))
                total_copied += 1
            for img in val_images:
                shutil.copy(os.path.join(class_path, img), 
                           os.path.join(split_path, 'val', class_name))
                total_copied += 1
            for img in test_images:
                shutil.copy(os.path.join(class_path, img), 
                           os.path.join(split_path, 'test', class_name))
                total_copied += 1
        
        flash(f'Dataset berhasil di-split! Total {total_copied} gambar.', 'success')
        
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    
    return redirect(url_for('admin.training'))


@admin_bp.route('/training/start', methods=['POST'])
@admin_required
def start_training():
    """Start model training."""
    global training_state
    
    if training_state['is_running']:
        flash('Training sedang berjalan!', 'warning')
        return redirect(url_for('admin.training'))
    
    try:
        # Get parameters
        model_name = request.form.get('model_name', 'daun-padi')
        epochs = int(request.form.get('epochs', 20))
        batch_size = int(request.form.get('batch_size', 32))
        learning_rate = float(request.form.get('learning_rate', 0.001))
        dense_units = int(request.form.get('dense_units', 256))
        dropout_rate = float(request.form.get('dropout_rate', 0.0))
        use_augmentation = request.form.get('use_augmentation') == 'on'
        
        # Create session
        session_record = TrainingSession(
            model_name=model_name,
            status='pending',
            epochs=epochs,
            batch_size=batch_size,
            learning_rate=learning_rate,
            dense_units=dense_units,
            dropout_rate=dropout_rate,
            use_augmentation=use_augmentation
        )
        db.session.add(session_record)
        db.session.commit()
        
        # Start training in background
        training_state['is_running'] = True
        training_state['session_id'] = session_record.id
        training_state['model_name'] = model_name
        training_state['total_epochs'] = epochs
        training_state['current_epoch'] = 0
        training_state['history'] = []
        training_state['status'] = 'starting'
        training_state['error'] = None
        
        thread = threading.Thread(
            target=run_training,
            args=(current_app._get_current_object(), session_record.id)
        )
        thread.daemon = True
        thread.start()
        
        flash('Training dimulai!', 'success')
        
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
    
    return redirect(url_for('admin.training'))


def run_training(app, session_id):
    """Run training in background."""
    global training_state
    
    with app.app_context():
        session_record = TrainingSession.query.get(session_id)
        
        try:
            import tensorflow as tf
            from tensorflow.keras.models import Sequential
            from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
            from tensorflow.keras.preprocessing.image import ImageDataGenerator
            from tensorflow.keras.applications import MobileNetV2
            from tensorflow.keras.callbacks import Callback
            import numpy as np
            from sklearn.metrics import confusion_matrix
            
            session_record.status = 'running'
            session_record.started_at = datetime.utcnow()
            db.session.commit()
            
            training_state['status'] = 'loading_data'
            
            split_path = app.config.get('DATASET_SPLIT_PATH', '../splitted_dataset')
            train_path = os.path.join(split_path, 'train')
            val_path = os.path.join(split_path, 'val')
            test_path = os.path.join(split_path, 'test')
            
            # Data generators
            if session_record.use_augmentation:
                train_datagen = ImageDataGenerator(
                    rescale=1.0/255,
                    rotation_range=10,
                    zoom_range=0.2,
                    horizontal_flip=True,
                    width_shift_range=0.1,
                    height_shift_range=0.1,
                    shear_range=0.2,
                    brightness_range=[0.4, 1.5]
                )
            else:
                train_datagen = ImageDataGenerator(rescale=1.0/255)
            
            val_datagen = ImageDataGenerator(rescale=1.0/255)
            
            train_generator = train_datagen.flow_from_directory(
                train_path,
                target_size=(224, 224),
                batch_size=session_record.batch_size,
                class_mode='categorical'
            )
            
            val_generator = val_datagen.flow_from_directory(
                val_path,
                target_size=(224, 224),
                batch_size=session_record.batch_size,
                class_mode='categorical'
            )
            
            test_generator = val_datagen.flow_from_directory(
                test_path,
                target_size=(224, 224),
                batch_size=session_record.batch_size,
                class_mode='categorical',
                shuffle=False
            )
            
            num_classes = len(train_generator.class_indices)
            class_names = list(train_generator.class_indices.keys())
            session_record.set_class_names(class_names)
            
            training_state['status'] = 'building_model'
            
            # Build model
            base_model = MobileNetV2(weights='imagenet', include_top=False, input_shape=(224, 224, 3))
            base_model.trainable = False
            
            model = Sequential([
                base_model,
                GlobalAveragePooling2D(),
                Dense(session_record.dense_units, activation='relu'),
            ])
            
            if session_record.dropout_rate > 0:
                model.add(Dropout(session_record.dropout_rate))
            
            model.add(Dense(num_classes, activation='softmax'))
            
            model.compile(
                loss='categorical_crossentropy',
                optimizer=tf.keras.optimizers.Adam(learning_rate=session_record.learning_rate),
                metrics=['accuracy']
            )
            
            training_state['status'] = 'training'
            
            # Custom callback
            class ProgressCallback(Callback):
                def on_epoch_end(self, epoch, logs=None):
                    global training_state
                    training_state['current_epoch'] = epoch + 1
                    training_state['history'].append({
                        'epoch': epoch + 1,
                        'loss': float(logs['loss']),
                        'accuracy': float(logs['accuracy']),
                        'val_loss': float(logs['val_loss']),
                        'val_accuracy': float(logs['val_accuracy'])
                    })
            
            start_time = time.time()
            
            history = model.fit(
                train_generator,
                epochs=session_record.epochs,
                validation_data=val_generator,
                callbacks=[ProgressCallback()],
                verbose=0
            )
            
            duration = time.time() - start_time
            
            training_state['status'] = 'evaluating'
            
            # Evaluate
            test_loss, test_acc = model.evaluate(test_generator, verbose=0)
            y_pred = np.argmax(model.predict(test_generator, verbose=0), axis=1)
            y_true = test_generator.classes
            cm = confusion_matrix(y_true, y_pred)
            
            # Save models
            output_folder = app.config.get('TRAINING_OUTPUT_FOLDER', 'training_outputs')
            os.makedirs(output_folder, exist_ok=True)
            
            keras_path = os.path.join(output_folder, f"{session_record.model_name}.keras")
            h5_path = os.path.join(output_folder, f"{session_record.model_name}.h5")
            tflite_path = os.path.join(output_folder, f"{session_record.model_name}.tflite")
            
            model.save(keras_path)
            model.save(h5_path)
            
            converter = tf.lite.TFLiteConverter.from_keras_model(model)
            tflite_model = converter.convert()
            with open(tflite_path, 'wb') as f:
                f.write(tflite_model)
            
            # Update session
            session_record.status = 'completed'
            session_record.test_accuracy = float(test_acc)
            session_record.test_loss = float(test_loss)
            session_record.set_history({
                'loss': [float(x) for x in history.history['loss']],
                'accuracy': [float(x) for x in history.history['accuracy']],
                'val_loss': [float(x) for x in history.history['val_loss']],
                'val_accuracy': [float(x) for x in history.history['val_accuracy']]
            })
            session_record.set_confusion_matrix(cm.tolist())
            session_record.keras_path = keras_path
            session_record.h5_path = h5_path
            session_record.tflite_path = tflite_path
            session_record.duration_seconds = duration
            session_record.completed_at = datetime.utcnow()
            db.session.commit()
            
            training_state['status'] = 'completed'
            
        except Exception as e:
            session_record.status = 'failed'
            db.session.commit()
            training_state['status'] = 'failed'
            training_state['error'] = str(e)
        
        finally:
            training_state['is_running'] = False


@admin_bp.route('/training/status')
@admin_required
def training_status():
    """Get training status."""
    return jsonify(training_state)


@admin_bp.route('/training/<int:session_id>')
@admin_required
def training_detail(session_id):
    """Training session detail."""
    session_record = TrainingSession.query.get_or_404(session_id)
    return render_template('admin/training_detail.html', session=session_record)


@admin_bp.route('/training/<int:session_id>/download/<file_type>')
@admin_required
def download_model(session_id, file_type):
    """Download trained model."""
    from flask import send_file
    
    session_record = TrainingSession.query.get_or_404(session_id)
    
    file_map = {
        'keras': session_record.keras_path,
        'h5': session_record.h5_path,
        'tflite': session_record.tflite_path
    }
    
    file_path = file_map.get(file_type)
    if not file_path or not os.path.exists(file_path):
        flash('File tidak ditemukan', 'error')
        return redirect(url_for('admin.training_detail', session_id=session_id))
    
    return send_file(file_path, as_attachment=True)


# ============== HISTORY ==============

@admin_bp.route('/history')
@admin_required
def history():
    """Classification history page."""
    page = request.args.get('page', 1, type=int)
    per_page = 30
    disease = request.args.get('disease', '')
    
    query = ClassificationHistory.query
    if disease:
        query = query.filter(ClassificationHistory.disease_label == disease)
    
    histories = query.order_by(
        ClassificationHistory.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    # Get unique diseases
    diseases = db.session.query(
        ClassificationHistory.disease_label
    ).distinct().all()
    diseases = [d[0] for d in diseases]
    
    return render_template('admin/history.html', 
        histories=histories, 
        diseases=diseases,
        selected_disease=disease
    )


# ============== SETTINGS ==============

@admin_bp.route('/settings', methods=['GET', 'POST'])
@admin_required
def settings():
    """Admin settings page."""
    admin = Admin.query.get(session['admin_id'])
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'update_profile':
            admin.full_name = request.form.get('full_name', '')
            email = request.form.get('email', '').strip().lower()
            
            if email != admin.email:
                existing = Admin.query.filter_by(email=email).first()
                if existing:
                    flash('Email sudah digunakan', 'error')
                    return redirect(url_for('admin.settings'))
                admin.email = email
            
            db.session.commit()
            session['admin_email'] = admin.email
            session['admin_name'] = admin.full_name or admin.email
            flash('Profil berhasil diperbarui', 'success')
            
        elif action == 'change_password':
            old_password = request.form.get('old_password', '')
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')
            
            if not admin.check_password(old_password):
                flash('Password lama salah', 'error')
            elif new_password != confirm_password:
                flash('Password baru tidak cocok', 'error')
            elif len(new_password) < 6:
                flash('Password minimal 6 karakter', 'error')
            else:
                admin.set_password(new_password)
                db.session.commit()
                flash('Password berhasil diubah', 'success')
        
        return redirect(url_for('admin.settings'))
    
    return render_template('admin/settings.html', admin=admin)
