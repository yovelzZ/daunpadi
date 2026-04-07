"""
Dataset management routes for admin panel
File explorer-like interface for managing datasets
"""
from flask import Blueprint, render_template, request, jsonify, current_app, send_file, session, redirect, url_for
from functools import wraps
import os
import shutil
import zipfile
import tempfile
from werkzeug.utils import secure_filename
from PIL import Image
import io
import base64
from datetime import datetime

from models import db, Dataset, DatasetClass, DatasetImage

dataset_bp = Blueprint('dataset', __name__, url_prefix='/admin/dataset')

# Allowed image extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}


def admin_required(f):
    """Decorator to require admin login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function


def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_dataset_base_path():
    """Get base path for datasets - stored in flask-web-dashboard-backend/datasets/"""
    # Path to datasets folder inside the backend directory
    backend_dir = os.path.dirname(os.path.dirname(__file__))
    datasets_path = os.path.join(backend_dir, 'datasets')
    os.makedirs(datasets_path, exist_ok=True)
    return datasets_path


# ==================== Main Routes ====================

@dataset_bp.route('/')
@admin_required
def index():
    """Main dataset management page"""
    datasets = Dataset.query.order_by(Dataset.created_at.desc()).all()
    return render_template('admin/dataset.html', datasets=datasets)


@dataset_bp.route('/browse')
@dataset_bp.route('/browse/<int:dataset_id>')
@dataset_bp.route('/browse/<int:dataset_id>/<int:class_id>')
@admin_required
def browse(dataset_id=None, class_id=None):
    """Browse dataset contents - file explorer view"""
    datasets = Dataset.query.order_by(Dataset.created_at.desc()).all()
    current_dataset = None
    current_class = None
    classes = []
    images = []
    
    if dataset_id:
        current_dataset = Dataset.query.get_or_404(dataset_id)
        classes = current_dataset.classes.order_by(DatasetClass.name).all()
        
        if class_id:
            current_class = DatasetClass.query.get_or_404(class_id)
            images = current_class.images.order_by(DatasetImage.filename).all()
    
    return render_template('admin/dataset.html', 
                          datasets=datasets,
                          current_dataset=current_dataset,
                          current_class=current_class,
                          classes=classes,
                          images=images)


# ==================== Dataset CRUD ====================

@dataset_bp.route('/api/datasets', methods=['GET'])
@admin_required
def api_list_datasets():
    """API: List all datasets"""
    datasets = Dataset.query.order_by(Dataset.created_at.desc()).all()
    return jsonify([d.to_dict() for d in datasets])


@dataset_bp.route('/api/datasets/<int:dataset_id>', methods=['GET'])
@admin_required
def api_get_dataset(dataset_id):
    """API: Get single dataset"""
    dataset = Dataset.query.get_or_404(dataset_id)
    return jsonify(dataset.to_dict())


@dataset_bp.route('/api/datasets', methods=['POST'])
@admin_required
def api_create_dataset():
    """API: Create new empty dataset"""
    data = request.get_json()
    name = data.get('name', '').strip()
    description = data.get('description', '')
    
    if not name:
        return jsonify({'error': 'Dataset name is required'}), 400
    
    # Check if name already exists
    if Dataset.query.filter_by(name=name).first():
        return jsonify({'error': 'Dataset with this name already exists'}), 400
    
    # Create folder
    base_path = get_dataset_base_path()
    dataset_path = os.path.join(base_path, name)
    
    try:
        os.makedirs(dataset_path, exist_ok=True)
        
        # Create database record
        dataset = Dataset(
            name=name,
            description=description,
            path=dataset_path,
            is_active=Dataset.query.count() == 0  # First dataset is active
        )
        db.session.add(dataset)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Dataset created successfully',
            'dataset': dataset.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@dataset_bp.route('/api/datasets/<int:dataset_id>', methods=['PUT'])
@admin_required
def api_update_dataset(dataset_id):
    """API: Update dataset"""
    dataset = Dataset.query.get_or_404(dataset_id)
    data = request.get_json()
    
    if 'name' in data:
        new_name = data['name'].strip()
        if new_name and new_name != dataset.name:
            # Check if new name exists
            if Dataset.query.filter_by(name=new_name).first():
                return jsonify({'error': 'Dataset with this name already exists'}), 400
            
            # Rename folder
            old_path = dataset.path
            new_path = os.path.join(os.path.dirname(old_path), new_name)
            
            try:
                if os.path.exists(old_path):
                    os.rename(old_path, new_path)
                dataset.name = new_name
                dataset.path = new_path
            except Exception as e:
                return jsonify({'error': f'Failed to rename folder: {str(e)}'}), 500
    
    if 'description' in data:
        dataset.description = data['description']
    
    db.session.commit()
    return jsonify({'success': True, 'dataset': dataset.to_dict()})


@dataset_bp.route('/api/datasets/<int:dataset_id>', methods=['DELETE'])
@admin_required
def api_delete_dataset(dataset_id):
    """API: Delete dataset"""
    dataset = Dataset.query.get_or_404(dataset_id)
    
    try:
        # Delete folder
        if os.path.exists(dataset.path):
            shutil.rmtree(dataset.path)
        
        # Delete database record
        db.session.delete(dataset)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Dataset deleted successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@dataset_bp.route('/api/datasets/<int:dataset_id>/set-active', methods=['POST'])
@admin_required
def api_set_active(dataset_id):
    """API: Set dataset as active"""
    dataset = Dataset.query.get_or_404(dataset_id)
    dataset.set_active()
    return jsonify({'success': True, 'message': f'Dataset "{dataset.name}" set as active'})


# ==================== Class CRUD ====================

@dataset_bp.route('/api/datasets/<int:dataset_id>/classes', methods=['GET'])
@admin_required
def api_list_classes(dataset_id):
    """API: List classes in dataset"""
    dataset = Dataset.query.get_or_404(dataset_id)
    classes = dataset.classes.order_by(DatasetClass.name).all()
    return jsonify([c.to_dict() for c in classes])


@dataset_bp.route('/api/datasets/<int:dataset_id>/classes', methods=['POST'])
@admin_required
def api_create_class(dataset_id):
    """API: Create new class in dataset"""
    dataset = Dataset.query.get_or_404(dataset_id)
    data = request.get_json()
    name = data.get('name', '').strip()
    
    if not name:
        return jsonify({'error': 'Class name is required'}), 400
    
    # Check if class exists
    if DatasetClass.query.filter_by(dataset_id=dataset_id, name=name).first():
        return jsonify({'error': 'Class with this name already exists'}), 400
    
    # Create folder
    class_path = os.path.join(dataset.path, name)
    
    try:
        os.makedirs(class_path, exist_ok=True)
        
        # Create database record
        dataset_class = DatasetClass(
            dataset_id=dataset_id,
            name=name,
            description=data.get('description', '')
        )
        db.session.add(dataset_class)
        db.session.commit()
        
        # Update dataset stats
        dataset.update_stats()
        
        return jsonify({
            'success': True,
            'message': 'Class created successfully',
            'class': dataset_class.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@dataset_bp.route('/api/classes/<int:class_id>', methods=['PUT'])
@admin_required
def api_update_class(class_id):
    """API: Update class"""
    dataset_class = DatasetClass.query.get_or_404(class_id)
    data = request.get_json()
    
    if 'name' in data:
        new_name = data['name'].strip()
        if new_name and new_name != dataset_class.name:
            # Check if new name exists in same dataset
            if DatasetClass.query.filter_by(dataset_id=dataset_class.dataset_id, name=new_name).first():
                return jsonify({'error': 'Class with this name already exists'}), 400
            
            # Rename folder
            old_path = dataset_class.get_path()
            new_path = os.path.join(dataset_class.dataset.path, new_name)
            
            try:
                if os.path.exists(old_path):
                    os.rename(old_path, new_path)
                dataset_class.name = new_name
            except Exception as e:
                return jsonify({'error': f'Failed to rename folder: {str(e)}'}), 500
    
    if 'description' in data:
        dataset_class.description = data['description']
    
    db.session.commit()
    return jsonify({'success': True, 'class': dataset_class.to_dict()})


@dataset_bp.route('/api/classes/<int:class_id>', methods=['DELETE'])
@admin_required
def api_delete_class(class_id):
    """API: Delete class"""
    dataset_class = DatasetClass.query.get_or_404(class_id)
    dataset = dataset_class.dataset
    
    try:
        # Delete folder
        class_path = dataset_class.get_path()
        if os.path.exists(class_path):
            shutil.rmtree(class_path)
        
        # Delete database record
        db.session.delete(dataset_class)
        db.session.commit()
        
        # Update dataset stats
        dataset.update_stats()
        
        return jsonify({'success': True, 'message': 'Class deleted successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ==================== Image CRUD ====================

@dataset_bp.route('/api/classes/<int:class_id>/images', methods=['GET'])
@admin_required
def api_list_images(class_id):
    """API: List images in class"""
    dataset_class = DatasetClass.query.get_or_404(class_id)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    pagination = dataset_class.images.order_by(DatasetImage.filename).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'images': [img.to_dict() for img in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    })


@dataset_bp.route('/image/<int:image_id>')
@admin_required
def get_image(image_id):
    """Serve image file"""
    image = DatasetImage.query.get_or_404(image_id)
    image_path = image.get_path()
    
    if not os.path.exists(image_path):
        return jsonify({'error': 'Image file not found'}), 404
    
    return send_file(image_path)


@dataset_bp.route('/image/<int:image_id>/thumbnail')
@admin_required
def get_thumbnail(image_id):
    """Serve image thumbnail"""
    image = DatasetImage.query.get_or_404(image_id)
    image_path = image.get_path()
    
    if not os.path.exists(image_path):
        return jsonify({'error': 'Image file not found'}), 404
    
    # Generate thumbnail
    try:
        img = Image.open(image_path)
        img.thumbnail((150, 150))
        
        # Convert to bytes
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        buffer.seek(0)
        
        return send_file(buffer, mimetype='image/jpeg')
    except Exception as e:
        return send_file(image_path)


@dataset_bp.route('/api/images/<int:image_id>', methods=['DELETE'])
@admin_required
def api_delete_image(image_id):
    """API: Delete single image"""
    image = DatasetImage.query.get_or_404(image_id)
    dataset_class = image.dataset_class
    
    try:
        # Delete file
        image_path = image.get_path()
        if os.path.exists(image_path):
            os.remove(image_path)
        
        # Delete database record
        db.session.delete(image)
        db.session.commit()
        
        # Update class image count
        dataset_class.update_image_count()
        
        return jsonify({'success': True, 'message': 'Image deleted successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@dataset_bp.route('/api/images/bulk-delete', methods=['POST'])
@admin_required
def api_bulk_delete_images():
    """API: Delete multiple images"""
    data = request.get_json()
    image_ids = data.get('image_ids', [])
    
    if not image_ids:
        return jsonify({'error': 'No images selected'}), 400
    
    deleted = 0
    errors = []
    classes_to_update = set()
    
    for image_id in image_ids:
        image = DatasetImage.query.get(image_id)
        if not image:
            continue
        
        classes_to_update.add(image.class_id)
        
        try:
            image_path = image.get_path()
            if os.path.exists(image_path):
                os.remove(image_path)
            db.session.delete(image)
            deleted += 1
        except Exception as e:
            errors.append(f"Failed to delete {image.filename}: {str(e)}")
    
    db.session.commit()
    
    # Update class image counts
    for class_id in classes_to_update:
        dataset_class = DatasetClass.query.get(class_id)
        if dataset_class:
            dataset_class.update_image_count()
    
    return jsonify({
        'success': True,
        'deleted': deleted,
        'errors': errors
    })


@dataset_bp.route('/api/images/<int:image_id>/move', methods=['POST'])
@admin_required
def api_move_image(image_id):
    """API: Move image to another class"""
    image = DatasetImage.query.get_or_404(image_id)
    data = request.get_json()
    target_class_id = data.get('target_class_id')
    
    if not target_class_id:
        return jsonify({'error': 'Target class is required'}), 400
    
    target_class = DatasetClass.query.get_or_404(target_class_id)
    old_class = image.dataset_class
    
    if target_class.id == old_class.id:
        return jsonify({'error': 'Image is already in this class'}), 400
    
    # Check if file with same name exists in target
    if DatasetImage.query.filter_by(class_id=target_class_id, filename=image.filename).first():
        return jsonify({'error': f'File with name {image.filename} already exists in target class'}), 400
    
    try:
        # Move file
        old_path = image.get_path()
        new_path = os.path.join(target_class.get_path(), image.filename)
        
        if os.path.exists(old_path):
            shutil.move(old_path, new_path)
        
        # Update database
        image.class_id = target_class_id
        db.session.commit()
        
        # Update counts
        old_class.update_image_count()
        target_class.update_image_count()
        
        return jsonify({'success': True, 'message': 'Image moved successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ==================== Upload ====================

@dataset_bp.route('/api/upload', methods=['POST'])
@admin_required
def api_upload_images():
    """API: Upload images to a class"""
    class_id = request.form.get('class_id')
    
    if not class_id:
        return jsonify({'error': 'Class ID is required'}), 400
    
    dataset_class = DatasetClass.query.get_or_404(class_id)
    
    if 'files[]' not in request.files and 'files' not in request.files:
        return jsonify({'error': 'No files uploaded'}), 400
    
    files = request.files.getlist('files[]') or request.files.getlist('files')
    
    uploaded = 0
    errors = []
    
    for file in files:
        if file.filename == '':
            continue
        
        if not allowed_file(file.filename):
            errors.append(f'{file.filename}: Invalid file type')
            continue
        
        filename = secure_filename(file.filename)
        
        # Check if file exists
        if DatasetImage.query.filter_by(class_id=class_id, filename=filename).first():
            # Generate unique filename
            base, ext = os.path.splitext(filename)
            counter = 1
            while DatasetImage.query.filter_by(class_id=class_id, filename=filename).first():
                filename = f"{base}_{counter}{ext}"
                counter += 1
        
        try:
            # Save file
            file_path = os.path.join(dataset_class.get_path(), filename)
            file.save(file_path)
            
            # Get image info
            file_size = os.path.getsize(file_path)
            width, height = None, None
            try:
                with Image.open(file_path) as img:
                    width, height = img.size
            except:
                pass
            
            # Create database record
            image = DatasetImage(
                class_id=class_id,
                filename=filename,
                original_filename=file.filename,
                file_size=file_size,
                width=width,
                height=height
            )
            db.session.add(image)
            uploaded += 1
            
        except Exception as e:
            errors.append(f'{file.filename}: {str(e)}')
    
    db.session.commit()
    
    # Update class image count
    dataset_class.update_image_count()
    
    return jsonify({
        'success': True,
        'uploaded': uploaded,
        'errors': errors
    })


@dataset_bp.route('/api/upload-folder', methods=['POST'])
@admin_required
def api_upload_folder():
    """API: Upload entire folder structure (as zip or with webkitdirectory)"""
    dataset_id = request.form.get('dataset_id')
    dataset_name = request.form.get('dataset_name', '').strip()
    
    # Handle dataset creation or selection
    if dataset_id:
        dataset = Dataset.query.get_or_404(dataset_id)
    elif dataset_name:
        # Create new dataset
        if Dataset.query.filter_by(name=dataset_name).first():
            return jsonify({'error': 'Dataset with this name already exists'}), 400
        
        base_path = get_dataset_base_path()
        dataset_path = os.path.join(base_path, dataset_name)
        os.makedirs(dataset_path, exist_ok=True)
        
        dataset = Dataset(
            name=dataset_name,
            path=dataset_path,
            is_active=Dataset.query.count() == 0
        )
        db.session.add(dataset)
        db.session.commit()
    else:
        return jsonify({'error': 'Dataset ID or name is required'}), 400
    
    # Handle zip file upload
    if 'zip_file' in request.files:
        return handle_zip_upload(dataset, request.files['zip_file'])
    
    # Handle folder upload (webkitdirectory)
    if 'files[]' in request.files:
        return handle_folder_upload(dataset, request.files.getlist('files[]'))
    
    return jsonify({'error': 'No files uploaded'}), 400


def handle_zip_upload(dataset, zip_file):
    """Handle zip file upload - extract and process"""
    if not zip_file.filename.endswith('.zip'):
        return jsonify({'error': 'Only ZIP files are supported'}), 400
    
    uploaded_images = 0
    created_classes = []
    errors = []
    
    try:
        # Create temp directory
        with tempfile.TemporaryDirectory() as temp_dir:
            # Save and extract zip
            zip_path = os.path.join(temp_dir, 'upload.zip')
            zip_file.save(zip_path)
            
            with zipfile.ZipFile(zip_path, 'r') as zf:
                zf.extractall(temp_dir)
            
            # Find root folder (sometimes zip contains a single root folder)
            extracted_items = os.listdir(temp_dir)
            extracted_items = [i for i in extracted_items if i != 'upload.zip']
            
            root_dir = temp_dir
            if len(extracted_items) == 1 and os.path.isdir(os.path.join(temp_dir, extracted_items[0])):
                root_dir = os.path.join(temp_dir, extracted_items[0])
            
            # Process folders as classes
            for item in os.listdir(root_dir):
                item_path = os.path.join(root_dir, item)
                if os.path.isdir(item_path):
                    # Create or get class
                    class_name = item
                    dataset_class = DatasetClass.query.filter_by(
                        dataset_id=dataset.id, name=class_name
                    ).first()
                    
                    if not dataset_class:
                        # Create class folder
                        class_folder = os.path.join(dataset.path, class_name)
                        os.makedirs(class_folder, exist_ok=True)
                        
                        dataset_class = DatasetClass(
                            dataset_id=dataset.id,
                            name=class_name
                        )
                        db.session.add(dataset_class)
                        db.session.flush()  # Get ID
                        created_classes.append(class_name)
                    
                    # Process images in class folder
                    for img_file in os.listdir(item_path):
                        if not allowed_file(img_file):
                            continue
                        
                        img_path = os.path.join(item_path, img_file)
                        if not os.path.isfile(img_path):
                            continue
                        
                        filename = secure_filename(img_file)
                        
                        # Handle duplicates
                        if DatasetImage.query.filter_by(class_id=dataset_class.id, filename=filename).first():
                            base, ext = os.path.splitext(filename)
                            counter = 1
                            while DatasetImage.query.filter_by(class_id=dataset_class.id, filename=filename).first():
                                filename = f"{base}_{counter}{ext}"
                                counter += 1
                        
                        try:
                            # Copy image to dataset
                            dest_path = os.path.join(dataset_class.get_path(), filename)
                            shutil.copy2(img_path, dest_path)
                            
                            # Get image info
                            file_size = os.path.getsize(dest_path)
                            width, height = None, None
                            try:
                                with Image.open(dest_path) as img:
                                    width, height = img.size
                            except:
                                pass
                            
                            # Create record
                            image = DatasetImage(
                                class_id=dataset_class.id,
                                filename=filename,
                                original_filename=img_file,
                                file_size=file_size,
                                width=width,
                                height=height
                            )
                            db.session.add(image)
                            uploaded_images += 1
                        except Exception as e:
                            errors.append(f'{class_name}/{img_file}: {str(e)}')
        
        db.session.commit()
        dataset.update_stats()
        
        return jsonify({
            'success': True,
            'dataset': dataset.to_dict(),
            'uploaded_images': uploaded_images,
            'created_classes': created_classes,
            'errors': errors
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


def handle_folder_upload(dataset, files):
    """Handle folder upload via webkitdirectory"""
    uploaded_images = 0
    created_classes = []
    errors = []
    class_cache = {}
    
    for file in files:
        if file.filename == '':
            continue
        
        # Parse path to get class name
        # webkitdirectory gives paths like "folder/class/image.jpg"
        path_parts = file.filename.replace('\\', '/').split('/')
        
        if len(path_parts) < 2:
            continue
        
        # Get class name (second to last part for nested, or first for direct)
        if len(path_parts) >= 2:
            class_name = path_parts[-2]  # Parent folder of image
        else:
            class_name = path_parts[0]
        
        image_filename = path_parts[-1]
        
        if not allowed_file(image_filename):
            continue
        
        # Get or create class
        if class_name not in class_cache:
            dataset_class = DatasetClass.query.filter_by(
                dataset_id=dataset.id, name=class_name
            ).first()
            
            if not dataset_class:
                class_folder = os.path.join(dataset.path, class_name)
                os.makedirs(class_folder, exist_ok=True)
                
                dataset_class = DatasetClass(
                    dataset_id=dataset.id,
                    name=class_name
                )
                db.session.add(dataset_class)
                db.session.flush()
                created_classes.append(class_name)
            
            class_cache[class_name] = dataset_class
        else:
            dataset_class = class_cache[class_name]
        
        filename = secure_filename(image_filename)
        
        # Handle duplicates
        if DatasetImage.query.filter_by(class_id=dataset_class.id, filename=filename).first():
            base, ext = os.path.splitext(filename)
            counter = 1
            while DatasetImage.query.filter_by(class_id=dataset_class.id, filename=filename).first():
                filename = f"{base}_{counter}{ext}"
                counter += 1
        
        try:
            file_path = os.path.join(dataset_class.get_path(), filename)
            file.save(file_path)
            
            file_size = os.path.getsize(file_path)
            width, height = None, None
            try:
                with Image.open(file_path) as img:
                    width, height = img.size
            except:
                pass
            
            image = DatasetImage(
                class_id=dataset_class.id,
                filename=filename,
                original_filename=image_filename,
                file_size=file_size,
                width=width,
                height=height
            )
            db.session.add(image)
            uploaded_images += 1
        except Exception as e:
            errors.append(f'{file.filename}: {str(e)}')
    
    db.session.commit()
    dataset.update_stats()
    
    return jsonify({
        'success': True,
        'dataset': dataset.to_dict(),
        'uploaded_images': uploaded_images,
        'created_classes': created_classes,
        'errors': errors
    })


# ==================== Sync & Scan ====================

@dataset_bp.route('/api/datasets/<int:dataset_id>/sync', methods=['POST'])
@admin_required
def api_sync_dataset(dataset_id):
    """API: Sync database with filesystem - scan for new/deleted files"""
    dataset = Dataset.query.get_or_404(dataset_id)
    
    if not os.path.exists(dataset.path):
        return jsonify({'error': 'Dataset folder not found'}), 404
    
    added_images = 0
    removed_images = 0
    added_classes = 0
    removed_classes = 0
    
    try:
        # Get existing classes from filesystem
        fs_classes = set()
        for item in os.listdir(dataset.path):
            item_path = os.path.join(dataset.path, item)
            if os.path.isdir(item_path):
                fs_classes.add(item)
        
        # Get existing classes from database
        db_classes = {c.name: c for c in dataset.classes}
        
        # Add new classes
        for class_name in fs_classes:
            if class_name not in db_classes:
                dataset_class = DatasetClass(
                    dataset_id=dataset.id,
                    name=class_name
                )
                db.session.add(dataset_class)
                db.session.flush()
                db_classes[class_name] = dataset_class
                added_classes += 1
        
        # Remove deleted classes
        for class_name in list(db_classes.keys()):
            if class_name not in fs_classes:
                db.session.delete(db_classes[class_name])
                del db_classes[class_name]
                removed_classes += 1
        
        # Sync images for each class
        for class_name, dataset_class in db_classes.items():
            class_path = os.path.join(dataset.path, class_name)
            
            # Get filesystem images
            fs_images = set()
            for img in os.listdir(class_path):
                if allowed_file(img):
                    fs_images.add(img)
            
            # Get database images
            db_images = {img.filename: img for img in dataset_class.images}
            
            # Add new images
            for filename in fs_images:
                if filename not in db_images:
                    file_path = os.path.join(class_path, filename)
                    file_size = os.path.getsize(file_path)
                    width, height = None, None
                    try:
                        with Image.open(file_path) as img:
                            width, height = img.size
                    except:
                        pass
                    
                    image = DatasetImage(
                        class_id=dataset_class.id,
                        filename=filename,
                        original_filename=filename,
                        file_size=file_size,
                        width=width,
                        height=height
                    )
                    db.session.add(image)
                    added_images += 1
            
            # Remove deleted images
            for filename in list(db_images.keys()):
                if filename not in fs_images:
                    db.session.delete(db_images[filename])
                    removed_images += 1
            
            # Update image count
            dataset_class.image_count = len(fs_images)
        
        db.session.commit()
        dataset.update_stats()
        
        return jsonify({
            'success': True,
            'added_classes': added_classes,
            'removed_classes': removed_classes,
            'added_images': added_images,
            'removed_images': removed_images
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@dataset_bp.route('/api/scan-existing', methods=['POST'])
@admin_required
def api_scan_existing():
    """API: Scan for existing dataset folders and import to database"""
    data = request.get_json()
    folder_path = data.get('path', '').strip()
    
    if not folder_path:
        return jsonify({'error': 'Folder path is required'}), 400
    
    # Try multiple path resolutions
    possible_paths = []
    
    if os.path.isabs(folder_path):
        possible_paths.append(folder_path)
    else:
        # Try relative to datasets folder
        base_path = get_dataset_base_path()
        possible_paths.append(os.path.join(base_path, folder_path))
        
        # Try relative to project root (parent of backend)
        backend_dir = os.path.dirname(os.path.dirname(__file__))
        project_root = os.path.dirname(backend_dir)
        possible_paths.append(os.path.join(project_root, folder_path))
        
        # Try relative to backend dir
        possible_paths.append(os.path.join(backend_dir, folder_path))
    
    # Find the first valid path
    folder_path = None
    for path in possible_paths:
        if os.path.exists(path) and os.path.isdir(path):
            folder_path = os.path.abspath(path)
            break
    
    if not folder_path:
        return jsonify({'error': f'Folder not found. Tried: {", ".join(possible_paths)}'}), 404
    
    dataset_name = os.path.basename(folder_path)
    
    # Check if dataset exists
    if Dataset.query.filter_by(name=dataset_name).first():
        return jsonify({'error': 'Dataset with this name already exists in database'}), 400
    
    try:
        # Create dataset
        dataset = Dataset(
            name=dataset_name,
            path=folder_path,
            is_active=Dataset.query.count() == 0
        )
        db.session.add(dataset)
        db.session.flush()
        
        total_images = 0
        classes_created = []
        
        # Scan for classes (subfolders)
        for item in os.listdir(folder_path):
            item_path = os.path.join(folder_path, item)
            if os.path.isdir(item_path):
                # Create class
                dataset_class = DatasetClass(
                    dataset_id=dataset.id,
                    name=item
                )
                db.session.add(dataset_class)
                db.session.flush()
                classes_created.append(item)
                
                # Scan images in class
                image_count = 0
                for img_file in os.listdir(item_path):
                    if allowed_file(img_file):
                        file_path = os.path.join(item_path, img_file)
                        if os.path.isfile(file_path):
                            file_size = os.path.getsize(file_path)
                            width, height = None, None
                            try:
                                with Image.open(file_path) as img:
                                    width, height = img.size
                            except:
                                pass
                            
                            image = DatasetImage(
                                class_id=dataset_class.id,
                                filename=img_file,
                                original_filename=img_file,
                                file_size=file_size,
                                width=width,
                                height=height
                            )
                            db.session.add(image)
                            image_count += 1
                
                dataset_class.image_count = image_count
                total_images += image_count
        
        dataset.total_classes = len(classes_created)
        dataset.total_images = total_images
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'dataset': dataset.to_dict(),
            'classes_created': classes_created,
            'total_images': total_images
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ==================== Statistics ====================

@dataset_bp.route('/api/datasets/<int:dataset_id>/stats', methods=['GET'])
@admin_required
def api_dataset_stats(dataset_id):
    """API: Get detailed dataset statistics"""
    dataset = Dataset.query.get_or_404(dataset_id)
    
    class_stats = []
    for cls in dataset.classes:
        # Calculate average image size
        images = cls.images.all()
        avg_size = sum(img.file_size or 0 for img in images) / len(images) if images else 0
        
        class_stats.append({
            'name': cls.name,
            'image_count': cls.image_count,
            'average_size': avg_size
        })
    
    return jsonify({
        'dataset': dataset.to_dict(),
        'class_stats': class_stats,
        'total_images': dataset.total_images,
        'total_classes': dataset.total_classes
    })
