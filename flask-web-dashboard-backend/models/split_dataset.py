"""
Split Dataset model for tracking dataset splits
"""
from . import db
from datetime import datetime
import os
import json


class SplitDataset(db.Model):
    """Model for tracking split datasets"""
    __tablename__ = 'split_datasets'
    
    id = db.Column(db.Integer, primary_key=True)
    source_dataset_id = db.Column(db.Integer, db.ForeignKey('datasets.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    path = db.Column(db.String(500), nullable=False)
    
    # Split configuration
    train_ratio = db.Column(db.Float, default=0.7)
    val_ratio = db.Column(db.Float, default=0.15)
    test_ratio = db.Column(db.Float, default=0.15)
    
    # Split counts
    train_count = db.Column(db.Integer, default=0)
    val_count = db.Column(db.Integer, default=0)
    test_count = db.Column(db.Integer, default=0)
    
    # Per-class counts stored as JSON
    per_class_counts = db.Column(db.Text)  # JSON string
    
    is_active = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    source_dataset = db.relationship('Dataset', backref=db.backref('splits', lazy='dynamic'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'source_dataset_id': self.source_dataset_id,
            'source_dataset_name': self.source_dataset.name if self.source_dataset else None,
            'name': self.name,
            'path': self.path,
            'train_ratio': self.train_ratio,
            'val_ratio': self.val_ratio,
            'test_ratio': self.test_ratio,
            'train_count': self.train_count,
            'val_count': self.val_count,
            'test_count': self.test_count,
            'per_class_counts': json.loads(self.per_class_counts) if self.per_class_counts else {},
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def set_per_class_counts(self, counts_dict):
        """Set per-class counts from dictionary"""
        self.per_class_counts = json.dumps(counts_dict)
    
    def get_per_class_counts(self):
        """Get per-class counts as dictionary"""
        return json.loads(self.per_class_counts) if self.per_class_counts else {}
    
    @staticmethod
    def get_active():
        """Get currently active split dataset"""
        return SplitDataset.query.filter_by(is_active=True).first()
    
    def set_active(self):
        """Set this split as active"""
        SplitDataset.query.update({SplitDataset.is_active: False})
        self.is_active = True
        db.session.commit()
    
    def get_split_path(self):
        """Get the base path for this split dataset"""
        return self.path
    
    def get_train_path(self):
        """Get path to train folder"""
        return os.path.join(self.path, 'train')
    
    def get_val_path(self):
        """Get path to validation folder"""
        return os.path.join(self.path, 'val')
    
    def get_test_path(self):
        """Get path to test folder"""
        return os.path.join(self.path, 'test')
