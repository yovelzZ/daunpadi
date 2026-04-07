"""
Dataset models for managing uploaded datasets
"""
from . import db
from datetime import datetime
import os


class Dataset(db.Model):
    """Main dataset model - represents a dataset folder"""
    __tablename__ = 'datasets'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    path = db.Column(db.String(500), nullable=False)  # Relative path to dataset
    total_images = db.Column(db.Integer, default=0)
    total_classes = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)  # Currently active dataset for training
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    classes = db.relationship('DatasetClass', backref='dataset', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self):
        # Get classes with their actual image counts
        classes_data = [c.to_dict() for c in self.classes]
        # Calculate total images from actual counts
        total_images = sum(c['image_count'] for c in classes_data)
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'path': self.path,
            'total_images': total_images,
            'total_classes': len(classes_data),
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'classes': classes_data
        }
    
    def update_stats(self):
        """Update total images and classes count"""
        self.total_classes = self.classes.count()
        # Use actual counts from relationship instead of denormalized column
        self.total_images = sum(c.images.count() for c in self.classes)
        db.session.commit()
    
    @staticmethod
    def get_active():
        """Get currently active dataset"""
        return Dataset.query.filter_by(is_active=True).first()
    
    def set_active(self):
        """Set this dataset as active"""
        # Deactivate all other datasets
        Dataset.query.update({Dataset.is_active: False})
        self.is_active = True
        db.session.commit()


class DatasetClass(db.Model):
    """Dataset class model - represents a class/folder within dataset"""
    __tablename__ = 'dataset_classes'
    
    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey('datasets.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    image_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    images = db.relationship('DatasetImage', backref='dataset_class', lazy='dynamic', cascade='all, delete-orphan')
    
    # Unique constraint: class name must be unique within a dataset
    __table_args__ = (
        db.UniqueConstraint('dataset_id', 'name', name='unique_class_in_dataset'),
    )
    
    def to_dict(self, include_images=False):
        # Use actual count from relationship instead of denormalized column
        actual_count = self.images.count()
        result = {
            'id': self.id,
            'dataset_id': self.dataset_id,
            'name': self.name,
            'description': self.description,
            'image_count': actual_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        if include_images:
            result['images'] = [img.to_dict() for img in self.images]
        return result
    
    def update_image_count(self):
        """Update image count for this class"""
        self.image_count = self.images.count()
        db.session.commit()
        # Also update parent dataset stats
        self.dataset.update_stats()
    
    def get_path(self):
        """Get full path to this class folder"""
        return os.path.join(self.dataset.path, self.name)


class DatasetImage(db.Model):
    """Dataset image model - represents an image file"""
    __tablename__ = 'dataset_images'
    
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('dataset_classes.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255))  # Original name before any rename
    file_size = db.Column(db.Integer)  # Size in bytes
    width = db.Column(db.Integer)
    height = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint: filename must be unique within a class
    __table_args__ = (
        db.UniqueConstraint('class_id', 'filename', name='unique_image_in_class'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'class_id': self.class_id,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'file_size': self.file_size,
            'width': self.width,
            'height': self.height,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'class_name': self.dataset_class.name if self.dataset_class else None
        }
    
    def get_path(self):
        """Get full path to this image file"""
        return os.path.join(self.dataset_class.get_path(), self.filename)
    
    def get_url(self):
        """Get URL to access this image"""
        return f"/admin/dataset/image/{self.id}"
