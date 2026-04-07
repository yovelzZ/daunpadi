"""
Classification History model
"""
from datetime import datetime
import json
from . import db


class ClassificationHistory(db.Model):
    """Classification history model."""
    __tablename__ = 'classification_history'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    disease_label = db.Column(db.String(100), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    image_url = db.Column(db.Text, nullable=True)
    all_probabilities = db.Column(db.Text, nullable=True)  # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def set_probabilities(self, probabilities_dict):
        """Set probabilities from dictionary."""
        self.all_probabilities = json.dumps(probabilities_dict)

    def get_probabilities(self):
        """Get probabilities as dictionary."""
        if self.all_probabilities:
            return json.loads(self.all_probabilities)
        return {}

    def to_dict(self):
        """Convert history to dictionary."""
        return {
            'id': str(self.id),
            'user_id': str(self.user_id),
            'disease_label': self.disease_label,
            'confidence': self.confidence,
            'image_url': self.image_url,
            'all_probabilities': self.get_probabilities(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<ClassificationHistory {self.id} - {self.disease_label}>'
