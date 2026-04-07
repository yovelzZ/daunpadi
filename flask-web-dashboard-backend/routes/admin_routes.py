"""
Admin Routes for Web Dashboard - Enhanced Version
Full CRUD operations for Users, History, and Training with visualizations
"""
import os
import io
import json
import shutil
import time
import base64
import random
import threading
import numpy as np
from datetime import datetime
from functools import wraps
from flask import (
    render_template, request, redirect, url_for, 
    flash, session, jsonify, current_app, send_file
)
from sklearn.model_selection import train_test_split
from . import admin_bp
from models import db, User, Admin, ClassificationHistory, TrainingSession, Dataset, SplitDataset


def get_active_dataset_path():
    """Get the path of the currently active dataset from DB, or fallback to config."""
    active_dataset = Dataset.query.filter_by(is_active=True).first()
    if active_dataset and os.path.exists(active_dataset.path):
        return active_dataset.path
    return current_app.config.get('DATASET_ORIGINAL_PATH', '../Citra Daun Padi')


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


# ============== USERS CRUD ==============

@admin_bp.route('/users')
@admin_required
def users():
    """Users management page."""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    search = request.args.get('search', '')
    status_filter = request.args.get('status', '')
    
    query = User.query
    if search:
        query = query.filter(
            (User.email.ilike(f'%{search}%')) | 
            (User.full_name.ilike(f'%{search}%'))
        )
    if status_filter == 'active':
        query = query.filter_by(is_active=True)
    elif status_filter == 'inactive':
        query = query.filter_by(is_active=False)
    
    users = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('admin/users.html', 
        users=users, 
        search=search,
        status_filter=status_filter
    )


@admin_bp.route('/users/create', methods=['GET', 'POST'])
@admin_required
def create_user():
    """Create new user."""
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        full_name = request.form.get('full_name', '').strip()
        is_active = request.form.get('is_active') == 'on'
        
        if not email or not password:
            flash('Email dan password harus diisi', 'error')
            return render_template('admin/user_form.html', user=None)
        
        if User.query.filter_by(email=email).first():
            flash('Email sudah terdaftar', 'error')
            return render_template('admin/user_form.html', user=None)
        
        user = User(email=email, full_name=full_name or email.split('@')[0], is_active=is_active)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash(f'User {email} berhasil dibuat', 'success')
        return redirect(url_for('admin.users'))
    
    return render_template('admin/user_form.html', user=None)


@admin_bp.route('/users/<int:user_id>')
@admin_required
def user_detail(user_id):
    """User detail page."""
    user = User.query.get_or_404(user_id)
    histories = ClassificationHistory.query.filter_by(
        user_id=user_id
    ).order_by(ClassificationHistory.created_at.desc()).limit(50).all()
    
    # Stats
    total_classifications = ClassificationHistory.query.filter_by(user_id=user_id).count()
    disease_counts = db.session.query(
        ClassificationHistory.disease_label,
        db.func.count(ClassificationHistory.id)
    ).filter_by(user_id=user_id).group_by(ClassificationHistory.disease_label).all()
    
    return render_template('admin/user_detail.html', 
        user=user, 
        histories=histories,
        total_classifications=total_classifications,
        disease_counts=disease_counts
    )


@admin_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_user(user_id):
    """Edit user."""
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        full_name = request.form.get('full_name', '').strip()
        is_active = request.form.get('is_active') == 'on'
        new_password = request.form.get('new_password', '')
        
        if email != user.email:
            if User.query.filter_by(email=email).first():
                flash('Email sudah digunakan', 'error')
                return render_template('admin/user_form.html', user=user)
            user.email = email
        
        user.full_name = full_name
        user.is_active = is_active
        
        if new_password:
            user.set_password(new_password)
        
        db.session.commit()
        flash(f'User {email} berhasil diperbarui', 'success')
        return redirect(url_for('admin.user_detail', user_id=user_id))
    
    return render_template('admin/user_form.html', user=user)


@admin_bp.route('/users/<int:user_id>/toggle-status', methods=['POST'])
@admin_required
def toggle_user_status(user_id):
    """Toggle user active status."""
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    
    status = 'aktif' if user.is_active else 'nonaktif'
    flash(f'User {user.email} berhasil di-{status}kan', 'success')
    return redirect(request.referrer or url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    """Delete user and all their history."""
    user = User.query.get_or_404(user_id)
    email = user.email
    
    # Delete related histories first
    ClassificationHistory.query.filter_by(user_id=user_id).delete()
    db.session.delete(user)
    db.session.commit()
    
    flash(f'User {email} dan semua riwayatnya berhasil dihapus', 'success')
    return redirect(url_for('admin.users'))


# ============== HISTORY CRUD ==============

@admin_bp.route('/history')
@admin_required
def history():
    """Classification history page."""
    page = request.args.get('page', 1, type=int)
    per_page = 30
    disease = request.args.get('disease', '')
    user_id = request.args.get('user_id', '', type=str)
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    query = ClassificationHistory.query
    
    if disease:
        query = query.filter(ClassificationHistory.disease_label == disease)
    
    if user_id:
        query = query.filter(ClassificationHistory.user_id == int(user_id))
    
    if date_from:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(ClassificationHistory.created_at >= from_date)
        except ValueError:
            pass
    
    if date_to:
        try:
            to_date = datetime.strptime(date_to, '%Y-%m-%d')
            to_date = to_date.replace(hour=23, minute=59, second=59)
            query = query.filter(ClassificationHistory.created_at <= to_date)
        except ValueError:
            pass
    
    histories = query.order_by(
        ClassificationHistory.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    # Get unique diseases
    diseases = db.session.query(
        ClassificationHistory.disease_label
    ).distinct().all()
    diseases = [d[0] for d in diseases]
    
    # Get all users for filter
    users_list = User.query.order_by(User.email).all()
    
    return render_template('admin/history.html', 
        histories=histories, 
        diseases=diseases,
        users_list=users_list,
        selected_disease=disease,
        selected_user_id=user_id,
        date_from=date_from,
        date_to=date_to
    )


@admin_bp.route('/history/<int:history_id>')
@admin_required
def history_detail(history_id):
    """View single history detail."""
    history_item = ClassificationHistory.query.get_or_404(history_id)
    return render_template('admin/history_detail.html', history=history_item)


@admin_bp.route('/history/<int:history_id>/delete', methods=['POST'])
@admin_required
def delete_history(history_id):
    """Delete single history."""
    history_item = ClassificationHistory.query.get_or_404(history_id)
    
    # Delete image file if exists
    if history_item.image_url:
        try:
            if '/images/' in history_item.image_url:
                filename = history_item.image_url.split('/images/')[-1]
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                if os.path.exists(filepath):
                    os.remove(filepath)
        except Exception:
            pass
    
    db.session.delete(history_item)
    db.session.commit()
    
    flash('Riwayat berhasil dihapus', 'success')
    return redirect(request.referrer or url_for('admin.history'))


@admin_bp.route('/history/clear', methods=['POST'])
@admin_required
def clear_history():
    """Clear all history."""
    # Delete all image files
    histories = ClassificationHistory.query.all()
    for h in histories:
        if h.image_url:
            try:
                if '/images/' in h.image_url:
                    filename = h.image_url.split('/images/')[-1]
                    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                    if os.path.exists(filepath):
                        os.remove(filepath)
            except Exception:
                pass
    
    count = ClassificationHistory.query.delete()
    db.session.commit()
    
    flash(f'{count} riwayat berhasil dihapus', 'success')
    return redirect(url_for('admin.history'))


@admin_bp.route('/history/export')
@admin_required
def export_history():
    """Export history to CSV."""
    import csv
    from io import StringIO
    
    histories = ClassificationHistory.query.order_by(
        ClassificationHistory.created_at.desc()
    ).all()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'User ID', 'Email', 'Disease', 'Confidence', 'Created At', 'Image URL'])
    
    for h in histories:
        writer.writerow([
            h.id,
            h.user_id,
            h.user.email if h.user else 'Unknown',
            h.disease_label,
            f"{h.confidence:.4f}",
            h.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            h.image_url or ''
        ])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'classification_history_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )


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
    'message': '',
    'error': None,
    'metrics': {}
}


@admin_bp.route('/training')
@admin_required
def training():
    """Training page - Dataset Tab."""
    # Get dataset paths (use active dataset from DB)
    dataset_path = get_active_dataset_path()
    split_path = current_app.config.get('DATASET_SPLIT_PATH', '../splitted_dataset')
    
    # Get active dataset info
    active_dataset = Dataset.query.filter_by(is_active=True).first()
    
    # Original dataset info
    classes = []
    class_counts = {}
    total_images = 0
    
    if os.path.exists(dataset_path):
        classes = [d for d in os.listdir(dataset_path) 
                   if os.path.isdir(os.path.join(dataset_path, d))]
        for cls in classes:
            cls_path = os.path.join(dataset_path, cls)
            images = [f for f in os.listdir(cls_path) 
                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            class_counts[cls] = len(images)
            total_images += len(images)
    
    # Split dataset info
    split_info = {}
    split_class_counts = {}
    if os.path.exists(split_path):
        for split_name in ['train', 'val', 'test']:
            sp = os.path.join(split_path, split_name)
            if os.path.exists(sp):
                split_info[split_name] = {'total': 0, 'classes': {}}
                for cls in os.listdir(sp):
                    cls_path = os.path.join(sp, cls)
                    if os.path.isdir(cls_path):
                        count = len([f for f in os.listdir(cls_path) 
                                    if f.lower().endswith(('.png', '.jpg', '.jpeg'))])
                        split_info[split_name]['classes'][cls] = count
                        split_info[split_name]['total'] += count
    
    # Training sessions history
    sessions = TrainingSession.query.order_by(
        TrainingSession.created_at.desc()
    ).limit(20).all()
    
    return render_template('admin/training.html',
        classes=classes,
        class_counts=class_counts,
        total_images=total_images,
        split_info=split_info,
        training_sessions=sessions,
        training_state=training_state,
        dataset_path=dataset_path,
        split_path=split_path,
        active_dataset=active_dataset
    )


@admin_bp.route('/training/dataset-info')
@admin_required
def get_dataset_info():
    """Get dataset info as JSON for AJAX."""
    dataset_path = get_active_dataset_path()
    
    # Original dataset
    original = {}
    class_names = []
    if os.path.exists(dataset_path):
        classes = [d for d in os.listdir(dataset_path) 
                   if os.path.isdir(os.path.join(dataset_path, d))]
        class_names = classes
        for cls in classes:
            cls_path = os.path.join(dataset_path, cls)
            images = [f for f in os.listdir(cls_path) 
                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            original[cls] = len(images)
    
    # Get active split from database
    active_split = SplitDataset.get_active()
    splitted = None
    
    if active_split:
        split_path = active_split.path
        if os.path.exists(split_path):
            splitted = {
                'id': active_split.id,
                'name': active_split.name,
                'train': active_split.train_count,
                'val': active_split.val_count,
                'test': active_split.test_count,
                'per_class': active_split.get_per_class_counts(),
                'source_dataset': active_split.source_dataset.name if active_split.source_dataset else None
            }
    
    # Get all available datasets for split selector
    all_datasets = Dataset.query.order_by(Dataset.created_at.desc()).all()
    datasets_list = [{'id': d.id, 'name': d.name, 'is_active': d.is_active, 'total_images': d.total_images} for d in all_datasets]
    
    return jsonify({
        'original': original,
        'splitted': splitted,
        'class_names': class_names,
        'available_datasets': datasets_list
    })


@admin_bp.route('/training/progress')
@admin_required
def get_training_progress():
    """Get training progress as JSON for AJAX polling."""
    # Convert history dict to list of epoch objects for frontend
    history_raw = training_state.get('history', {})
    history_list = []
    
    if isinstance(history_raw, dict) and 'accuracy' in history_raw:
        num_epochs = len(history_raw.get('accuracy', []))
        for i in range(num_epochs):
            history_list.append({
                'accuracy': history_raw['accuracy'][i] if i < len(history_raw.get('accuracy', [])) else 0,
                'val_accuracy': history_raw['val_accuracy'][i] if i < len(history_raw.get('val_accuracy', [])) else 0,
                'loss': history_raw['loss'][i] if i < len(history_raw.get('loss', [])) else 0,
                'val_loss': history_raw['val_loss'][i] if i < len(history_raw.get('val_loss', [])) else 0
            })
    elif isinstance(history_raw, list):
        history_list = history_raw
    
    return jsonify({
        'is_training': training_state['is_running'],
        'status': training_state.get('status', 'idle'),
        'message': training_state.get('message', ''),
        'error': training_state.get('error'),
        'session_id': training_state.get('session_id'),
        'progress': {
            'current_epoch': training_state.get('current_epoch', 0),
            'total_epochs': training_state.get('total_epochs', 0),
            'model_name': training_state.get('model_name', ''),
            'history': history_list
        }
    })


@admin_bp.route('/training/split', methods=['POST'])
@admin_required
def split_dataset():
    """Split dataset into train/val/test and save to database."""
    is_json = request.is_json
    
    try:
        # Get parameters
        if is_json:
            data = request.get_json()
            dataset_id = data.get('dataset_id')
            test_ratio = float(data.get('test_size', 0.15))
            val_ratio = float(data.get('val_size', 0.15))
            train_ratio = 1.0 - test_ratio - val_ratio
        else:
            dataset_id = request.form.get('dataset_id')
            train_ratio = float(request.form.get('train_ratio', 0.7))
            val_ratio = float(request.form.get('val_ratio', 0.15))
            test_ratio = float(request.form.get('test_ratio', 0.15))
        
        # Get source dataset
        if dataset_id:
            source_dataset = Dataset.query.get(dataset_id)
            if not source_dataset:
                if is_json:
                    return jsonify({'success': False, 'error': 'Dataset tidak ditemukan'})
                flash('Dataset tidak ditemukan', 'error')
                return redirect(url_for('admin.training'))
            dataset_path = source_dataset.path
        else:
            # Use active dataset
            source_dataset = Dataset.query.filter_by(is_active=True).first()
            if source_dataset:
                dataset_path = source_dataset.path
            else:
                dataset_path = get_active_dataset_path()
        
        if not os.path.exists(dataset_path):
            if is_json:
                return jsonify({'success': False, 'error': f'Dataset tidak ditemukan di: {dataset_path}'})
            flash(f'Dataset tidak ditemukan di: {dataset_path}', 'error')
            return redirect(url_for('admin.training'))
        
        classes = [d for d in os.listdir(dataset_path) 
                   if os.path.isdir(os.path.join(dataset_path, d))]
        
        if not classes:
            if is_json:
                return jsonify({'success': False, 'error': 'Tidak ada kelas ditemukan'})
            flash('Tidak ada kelas ditemukan dalam dataset', 'error')
            return redirect(url_for('admin.training'))
        
        # Generate split folder name and path (inside backend/split/)
        split_base_path = current_app.config.get('DATASET_SPLIT_PATH')
        os.makedirs(split_base_path, exist_ok=True)
        
        # Create unique split name based on source dataset and timestamp
        dataset_name = source_dataset.name if source_dataset else os.path.basename(dataset_path)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        split_name = f"{dataset_name}_split_{timestamp}"
        split_path = os.path.join(split_base_path, split_name)
        
        # Create folders
        for folder in ['train', 'val', 'test']:
            for class_name in classes:
                os.makedirs(os.path.join(split_path, folder, class_name), exist_ok=True)
        
        total_copied = 0
        train_count = 0
        val_count = 0
        test_count = 0
        per_class_counts = {}
        
        for class_name in classes:
            class_path = os.path.join(dataset_path, class_name)
            images = [f for f in os.listdir(class_path) 
                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            
            if len(images) < 3:
                per_class_counts[class_name] = {'train': 0, 'val': 0, 'test': 0}
                continue
            
            # Split using sklearn
            test_val_ratio = val_ratio + test_ratio
            train_imgs, test_val_imgs = train_test_split(
                images, test_size=test_val_ratio, random_state=42
            )
            
            if test_val_ratio > 0:
                val_from_test_val = val_ratio / test_val_ratio
                val_imgs, test_imgs = train_test_split(
                    test_val_imgs, test_size=(1 - val_from_test_val), random_state=42
                )
            else:
                val_imgs, test_imgs = [], []
            
            # Copy files and count
            class_train = 0
            class_val = 0
            class_test = 0
            
            for img in train_imgs:
                shutil.copy(
                    os.path.join(class_path, img), 
                    os.path.join(split_path, 'train', class_name)
                )
                total_copied += 1
                train_count += 1
                class_train += 1
            for img in val_imgs:
                shutil.copy(
                    os.path.join(class_path, img), 
                    os.path.join(split_path, 'val', class_name)
                )
                total_copied += 1
                val_count += 1
                class_val += 1
            for img in test_imgs:
                shutil.copy(
                    os.path.join(class_path, img), 
                    os.path.join(split_path, 'test', class_name)
                )
                total_copied += 1
                test_count += 1
                class_test += 1
            
            per_class_counts[class_name] = {
                'train': class_train,
                'val': class_val,
                'test': class_test
            }
        
        # Save to database
        split_record = SplitDataset(
            source_dataset_id=source_dataset.id if source_dataset else None,
            name=split_name,
            path=split_path,
            train_ratio=train_ratio,
            val_ratio=val_ratio,
            test_ratio=test_ratio,
            train_count=train_count,
            val_count=val_count,
            test_count=test_count,
            is_active=True
        )
        split_record.set_per_class_counts(per_class_counts)
        
        # Deactivate other splits and set this one as active
        SplitDataset.query.update({SplitDataset.is_active: False})
        db.session.add(split_record)
        db.session.commit()
        
        if is_json:
            return jsonify({
                'success': True, 
                'total': total_copied,
                'split': split_record.to_dict()
            })
        flash(f'Dataset berhasil di-split! Total {total_copied} gambar.', 'success')
        
    except Exception as e:
        db.session.rollback()
        if is_json:
            return jsonify({'success': False, 'error': str(e)})
        flash(f'Error saat split dataset: {str(e)}', 'error')
    
    return redirect(url_for('admin.training'))


@admin_bp.route('/training/sample-images')
@admin_required
def get_sample_images():
    """Get sample images from dataset as base64."""
    dataset_path = get_active_dataset_path()
    num_samples = request.args.get('num', 3, type=int)
    
    samples = {}
    
    if os.path.exists(dataset_path):
        classes = [d for d in os.listdir(dataset_path) 
                   if os.path.isdir(os.path.join(dataset_path, d))]
        
        for cls in classes:
            cls_path = os.path.join(dataset_path, cls)
            images = [f for f in os.listdir(cls_path) 
                     if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            
            if images:
                sample_imgs = random.sample(images, min(num_samples, len(images)))
                samples[cls] = []
                
                for img_name in sample_imgs:
                    img_path = os.path.join(cls_path, img_name)
                    try:
                        with open(img_path, 'rb') as f:
                            img_data = base64.b64encode(f.read()).decode('utf-8')
                            ext = img_name.rsplit('.', 1)[-1].lower()
                            mime = f'image/{ext}' if ext != 'jpg' else 'image/jpeg'
                            samples[cls].append({
                                'name': img_name,
                                'data': f'data:{mime};base64,{img_data}'
                            })
                    except Exception:
                        pass
    
    return jsonify(samples)


@admin_bp.route('/training/start', methods=['POST'])
@admin_required
def start_training():
    """Start training process."""
    global training_state
    is_json = request.is_json
    
    if training_state['is_running']:
        if is_json:
            return jsonify({'success': False, 'error': 'Training sedang berjalan!'})
        flash('Training sedang berjalan!', 'warning')
        return redirect(url_for('admin.training'))
    
    try:
        # Get all parameters from JSON or form
        if is_json:
            data = request.get_json()
            model_name = data.get('model_name', f'model_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
            epochs = int(data.get('epochs', 20))
            batch_size = int(data.get('batch_size', 32))
            learning_rate = float(data.get('learning_rate', 0.001))
            image_size = int(data.get('image_size', 224))
            dense_units = int(data.get('dense_units', 128))
            dropout_rate = float(data.get('dropout_rate', 0.5))
            trainable_base = data.get('trainable_base', False)
            rotation_range = int(data.get('rotation_range', 10))
            zoom_range = float(data.get('zoom_range', 0.2))
            horizontal_flip = data.get('horizontal_flip', True)
            vertical_flip = data.get('vertical_flip', False)
            save_keras = data.get('save_keras', True)
            save_h5 = data.get('save_h5', True)
            save_tflite = data.get('save_tflite', False)
            use_augmentation = True
        else:
            model_name = request.form.get('model_name', f'model_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
            epochs = int(request.form.get('epochs', 20))
            batch_size = int(request.form.get('batch_size', 32))
            learning_rate = float(request.form.get('learning_rate', 0.001))
            image_size = int(request.form.get('image_size', 224))
            dense_units = int(request.form.get('dense_units', 128))
            dropout_rate = float(request.form.get('dropout_rate', 0.5))
            trainable_base = request.form.get('trainable_base') == 'on'
            use_augmentation = request.form.get('use_augmentation') == 'on'
            rotation_range = int(request.form.get('rotation_range', 10))
            zoom_range = float(request.form.get('zoom_range', 0.2))
            horizontal_flip = request.form.get('horizontal_flip') == 'on'
            vertical_flip = request.form.get('vertical_flip') == 'on'
            save_keras = request.form.get('save_keras') == 'on'
            save_h5 = request.form.get('save_h5') == 'on'
            save_tflite = request.form.get('save_tflite') == 'on'
        
        # Create training session in database
        session_record = TrainingSession(
            model_name=model_name,
            status='pending',
            epochs=epochs,
            batch_size=batch_size,
            learning_rate=learning_rate,
            image_size=image_size,
            dense_units=dense_units,
            dropout_rate=dropout_rate,
            trainable_base=trainable_base,
            use_augmentation=use_augmentation,
            rotation_range=rotation_range,
            zoom_range=zoom_range,
            horizontal_flip=horizontal_flip,
            vertical_flip=vertical_flip
        )
        db.session.add(session_record)
        db.session.commit()
        
        # Update global state
        training_state['is_running'] = True
        training_state['session_id'] = session_record.id
        training_state['model_name'] = model_name
        training_state['total_epochs'] = epochs
        training_state['current_epoch'] = 0
        training_state['history'] = []
        training_state['status'] = 'starting'
        training_state['message'] = 'Memulai training...'
        training_state['error'] = None
        training_state['metrics'] = {}
        
        # Start training in background
        thread = threading.Thread(
            target=run_training,
            args=(
                current_app._get_current_object(), 
                session_record.id,
                {
                    'epochs': epochs,
                    'batch_size': batch_size,
                    'learning_rate': learning_rate,
                    'image_size': image_size,
                    'dense_units': dense_units,
                    'dropout_rate': dropout_rate,
                    'trainable_base': trainable_base,
                    'use_augmentation': use_augmentation,
                    'rotation_range': rotation_range,
                    'zoom_range': zoom_range,
                    'horizontal_flip': horizontal_flip,
                    'vertical_flip': vertical_flip,
                    'save_keras': save_keras,
                    'save_h5': save_h5,
                    'save_tflite': save_tflite,
                    'model_name': model_name
                }
            )
        )
        thread.daemon = True
        thread.start()
        
        if is_json:
            return jsonify({'success': True, 'session_id': session_record.id, 'message': 'Training dimulai!'})
        flash('Training dimulai!', 'success')
        
    except Exception as e:
        if is_json:
            return jsonify({'success': False, 'error': str(e)})
        flash(f'Error: {str(e)}', 'error')
    
    return redirect(url_for('admin.training'))


def run_training(app, session_id, params):
    """Background training function with full metrics."""
    global training_state
    
    with app.app_context():
        try:
            import tensorflow as tf
            from tensorflow.keras.models import Sequential
            from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
            from tensorflow.keras.applications import MobileNetV2
            from tensorflow.keras.preprocessing.image import ImageDataGenerator
            from sklearn.metrics import confusion_matrix, classification_report
            
            session_record = TrainingSession.query.get(session_id)
            session_record.status = 'running'
            session_record.started_at = datetime.utcnow()
            db.session.commit()
            
            # Get split path from active split in database, or fallback to config
            active_split = SplitDataset.get_active()
            if active_split and os.path.exists(active_split.path):
                split_path = active_split.path
            else:
                split_path = current_app.config.get('DATASET_SPLIT_PATH', '../splitted_dataset')
            
            train_path = os.path.join(split_path, 'train')
            val_path = os.path.join(split_path, 'val')
            test_path = os.path.join(split_path, 'test')
            
            # Update status
            training_state['status'] = 'loading_data'
            training_state['message'] = 'Memuat dataset...'
            
            # Data generators
            img_size = params.get('image_size', 224)
            if params['use_augmentation']:
                train_datagen = ImageDataGenerator(
                    rescale=1.0/255,
                    rotation_range=params['rotation_range'],
                    zoom_range=params['zoom_range'],
                    horizontal_flip=params['horizontal_flip'],
                    vertical_flip=params.get('vertical_flip', False),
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
                target_size=(img_size, img_size),
                batch_size=params['batch_size'],
                class_mode='categorical'
            )
            
            val_generator = val_datagen.flow_from_directory(
                val_path,
                target_size=(img_size, img_size),
                batch_size=params['batch_size'],
                class_mode='categorical'
            )
            
            test_generator = val_datagen.flow_from_directory(
                test_path,
                target_size=(img_size, img_size),
                batch_size=params['batch_size'],
                class_mode='categorical',
                shuffle=False
            )
            
            num_classes = len(train_generator.class_indices)
            class_names = list(train_generator.class_indices.keys())
            
            session_record.set_class_names(class_names)
            db.session.commit()
            
            # Build model
            training_state['status'] = 'building_model'
            training_state['message'] = 'Membangun model MobileNetV2...'
            
            base_model = MobileNetV2(
                weights='imagenet', 
                include_top=False, 
                input_shape=(img_size, img_size, 3)
            )
            base_model.trainable = params['trainable_base']
            
            model = Sequential([
                base_model,
                GlobalAveragePooling2D(),
                Dense(params['dense_units'], activation='relu'),
            ])
            
            if params['dropout_rate'] > 0:
                model.add(Dropout(params['dropout_rate']))
            
            model.add(Dense(num_classes, activation='softmax'))
            
            model.compile(
                loss='categorical_crossentropy',
                optimizer=tf.keras.optimizers.Adam(learning_rate=params['learning_rate']),
                metrics=['accuracy']
            )
            
            # Training with epoch callback
            training_state['status'] = 'training'
            training_state['message'] = 'Training model...'
            
            history_data = {'loss': [], 'accuracy': [], 'val_loss': [], 'val_accuracy': []}
            epoch_times = []
            start_time = time.time()
            
            for epoch in range(params['epochs']):
                epoch_start = time.time()
                
                history = model.fit(
                    train_generator,
                    steps_per_epoch=len(train_generator),
                    epochs=1,
                    validation_data=val_generator,
                    validation_steps=len(val_generator),
                    verbose=0
                )
                
                epoch_time = time.time() - epoch_start
                epoch_times.append(epoch_time)
                
                # Store history
                history_data['loss'].append(float(history.history['loss'][0]))
                history_data['accuracy'].append(float(history.history['accuracy'][0]))
                history_data['val_loss'].append(float(history.history['val_loss'][0]))
                history_data['val_accuracy'].append(float(history.history['val_accuracy'][0]))
                
                # Update training state
                training_state['current_epoch'] = epoch + 1
                training_state['history'] = history_data
                training_state['message'] = f'Epoch {epoch + 1}/{params["epochs"]} selesai ({epoch_time:.1f}s)'
                training_state['metrics'] = {
                    'train_loss': history_data['loss'][-1],
                    'train_acc': history_data['accuracy'][-1],
                    'val_loss': history_data['val_loss'][-1],
                    'val_acc': history_data['val_accuracy'][-1],
                    'epoch_time': epoch_time
                }
            
            # Evaluation
            training_state['status'] = 'evaluating'
            training_state['message'] = 'Evaluating model on test set...'
            
            test_loss, test_acc = model.evaluate(test_generator, verbose=0)
            
            # Predictions for confusion matrix
            y_pred = np.argmax(model.predict(test_generator, verbose=0), axis=1)
            y_true = test_generator.classes
            
            # Confusion matrix
            cm = confusion_matrix(y_true, y_pred)
            
            # Classification report
            report = classification_report(y_true, y_pred, target_names=class_names, output_dict=True)
            
            # Calculate TP, FN, FP, TN per class
            metrics_per_class = []
            for i, class_name in enumerate(class_names):
                TP = int(cm[i, i])
                FN = int(np.sum(cm[i, :]) - TP)
                FP = int(np.sum(cm[:, i]) - TP)
                TN = int(np.sum(cm) - (TP + FP + FN))
                metrics_per_class.append({
                    'class': class_name,
                    'TP': TP, 'FN': FN, 'FP': FP, 'TN': TN,
                    'precision': report[class_name]['precision'],
                    'recall': report[class_name]['recall'],
                    'f1_score': report[class_name]['f1-score']
                })
            
            total_time = time.time() - start_time
            
            # Save models
            training_state['status'] = 'saving'
            training_state['message'] = 'Menyimpan model...'
            
            output_folder = current_app.config.get('TRAINING_OUTPUT_FOLDER', 'training_outputs')
            os.makedirs(output_folder, exist_ok=True)
            
            saved_files = {}
            model_base_name = params['model_name']
            
            if params.get('save_keras', True):
                keras_path = os.path.join(output_folder, f'{model_base_name}.keras')
                model.save(keras_path)
                saved_files['keras'] = keras_path
                session_record.keras_path = keras_path
            
            if params.get('save_h5', True):
                h5_path = os.path.join(output_folder, f'{model_base_name}.h5')
                model.save(h5_path)
                saved_files['h5'] = h5_path
                session_record.h5_path = h5_path
            
            if params.get('save_tflite', True):
                tflite_path = os.path.join(output_folder, f'{model_base_name}.tflite')
                converter = tf.lite.TFLiteConverter.from_keras_model(model)
                tflite_model = converter.convert()
                with open(tflite_path, 'wb') as f:
                    f.write(tflite_model)
                saved_files['tflite'] = tflite_path
                session_record.tflite_path = tflite_path
            
            # Update session record
            session_record.status = 'completed'
            session_record.completed_at = datetime.utcnow()
            session_record.test_accuracy = float(test_acc)
            session_record.test_loss = float(test_loss)
            session_record.duration_seconds = total_time
            session_record.set_history(history_data)
            session_record.set_confusion_matrix(cm.tolist())
            
            # Store extended metrics
            extended_metrics = {
                'epoch_times': epoch_times,
                'metrics_per_class': metrics_per_class,
                'classification_report': report
            }
            session_record.training_history = json.dumps({
                **history_data,
                'extended': extended_metrics
            })
            
            db.session.commit()
            
            training_state['status'] = 'completed'
            training_state['message'] = f'Training selesai! Accuracy: {test_acc*100:.2f}%'
            
        except Exception as e:
            import traceback
            training_state['status'] = 'failed'
            training_state['error'] = str(e)
            training_state['message'] = f'Error: {str(e)}'
            
            session_record = TrainingSession.query.get(session_id)
            if session_record:
                session_record.status = 'failed'
                db.session.commit()
            
            print(f"Training error: {traceback.format_exc()}")
            
        finally:
            training_state['is_running'] = False


@admin_bp.route('/training/status')
@admin_required
def training_status():
    """Get current training status."""
    return jsonify(training_state)


@admin_bp.route('/training/<int:session_id>')
@admin_required
def training_detail(session_id):
    """Training session detail with full visualizations."""
    session_record = TrainingSession.query.get_or_404(session_id)
    
    # Parse extended history
    history = session_record.get_history()
    extended_metrics = history.get('extended', {}) if history else {}
    
    return render_template('admin/training_detail.html', 
        training=session_record,
        extended_metrics=extended_metrics
    )


@admin_bp.route('/training/<int:session_id>/delete', methods=['POST'])
@admin_required
def delete_training(session_id):
    """Delete training session and its files."""
    session_record = TrainingSession.query.get_or_404(session_id)
    
    # Delete model files
    for file_path in [session_record.keras_path, session_record.h5_path, session_record.tflite_path]:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
    
    db.session.delete(session_record)
    db.session.commit()
    
    flash('Training session berhasil dihapus', 'success')
    return redirect(url_for('admin.training'))


@admin_bp.route('/training/<int:session_id>/download/<file_type>')
@admin_required
def download_model(session_id, file_type):
    """Download trained model file."""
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


@admin_bp.route('/training/<int:session_id>/set-active', methods=['POST'])
@admin_required
def set_active_model(session_id):
    """Set a trained model as the active model for classification."""
    session_record = TrainingSession.query.get_or_404(session_id)
    
    if not session_record.keras_path or not os.path.exists(session_record.keras_path):
        flash('Model file tidak ditemukan', 'error')
        return redirect(url_for('admin.training_detail', session_id=session_id))
    
    # Update config to use this model
    current_app.config['MODEL_PATH'] = session_record.keras_path
    current_app.config['CLASS_NAMES'] = session_record.get_class_names()
    
    flash(f'Model {session_record.model_name} diaktifkan untuk klasifikasi', 'success')
    return redirect(url_for('admin.training_detail', session_id=session_id))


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
