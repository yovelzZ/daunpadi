"""
Training Session model
"""
from datetime import datetime
import json
from . import db


class TrainingSession(db.Model):
    """Training session model to track model training history."""
    __tablename__ = 'training_sessions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    model_name = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(50), default='pending')  # pending, running, completed, failed
    
    # Training config
    epochs = db.Column(db.Integer, default=20)
    batch_size = db.Column(db.Integer, default=32)
    learning_rate = db.Column(db.Float, default=0.001)
    image_size = db.Column(db.Integer, default=224)
    dense_units = db.Column(db.Integer, default=256)
    dropout_rate = db.Column(db.Float, default=0.0)
    trainable_base = db.Column(db.Boolean, default=False)
    use_augmentation = db.Column(db.Boolean, default=True)
    
    # Augmentation params
    rotation_range = db.Column(db.Integer, default=20)
    zoom_range = db.Column(db.Float, default=0.2)
    horizontal_flip = db.Column(db.Boolean, default=True)
    vertical_flip = db.Column(db.Boolean, default=False)
    
    # Split ratios
    train_ratio = db.Column(db.Float, default=0.8)
    val_ratio = db.Column(db.Float, default=0.1)
    test_ratio = db.Column(db.Float, default=0.1)
    
    # Results
    test_accuracy = db.Column(db.Float, nullable=True)
    test_loss = db.Column(db.Float, nullable=True)
    training_history = db.Column(db.Text, nullable=True)  # JSON string
    confusion_matrix = db.Column(db.Text, nullable=True)  # JSON string
    class_names = db.Column(db.Text, nullable=True)  # JSON string
    
    # File paths
    keras_path = db.Column(db.String(500), nullable=True)
    h5_path = db.Column(db.String(500), nullable=True)
    tflite_path = db.Column(db.String(500), nullable=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    # Training duration in seconds
    duration_seconds = db.Column(db.Float, nullable=True)

    def set_history(self, history_dict):
        """Set training history from dictionary."""
        self.training_history = json.dumps(history_dict)

    def get_history(self):
        """Get training history as dictionary."""
        if self.training_history:
            return json.loads(self.training_history)
        return {}

    def set_confusion_matrix(self, cm_list):
        """Set confusion matrix from list."""
        self.confusion_matrix = json.dumps(cm_list)

    def get_confusion_matrix(self):
        """Get confusion matrix as list."""
        if self.confusion_matrix:
            return json.loads(self.confusion_matrix)
        return []

    def set_class_names(self, names_list):
        """Set class names from list."""
        self.class_names = json.dumps(names_list)

    def get_class_names(self):
        """Get class names as list."""
        if self.class_names:
            return json.loads(self.class_names)
        return []

    def get_metrics_per_class(self):
        """Get TP/FN/FP/TN metrics per class from extended history."""
        history = self.get_history()
        if history and 'extended' in history:
            metrics = history['extended'].get('metrics_per_class', [])
            # Convert list to dict keyed by class name
            result = {}
            for m in metrics:
                result[m['class']] = {
                    'tp': m.get('TP', 0),
                    'fn': m.get('FN', 0),
                    'fp': m.get('FP', 0),
                    'tn': m.get('TN', 0),
                    'precision': m.get('precision', 0),
                    'recall': m.get('recall', 0),
                    'f1': m.get('f1_score', 0)
                }
            return result
        return {}

    def get_classification_report(self):
        """Get sklearn classification report from extended history."""
        history = self.get_history()
        if history and 'extended' in history:
            return history['extended'].get('classification_report', {})
        return {}

    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'model_name': self.model_name,
            'status': self.status,
            'epochs': self.epochs,
            'batch_size': self.batch_size,
            'learning_rate': self.learning_rate,
            'test_accuracy': self.test_accuracy,
            'test_loss': self.test_loss,
            'class_names': self.get_class_names(),
            'duration_seconds': self.duration_seconds,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
        }

    def __repr__(self):
        return f'<TrainingSession {self.id} - {self.model_name}>'
