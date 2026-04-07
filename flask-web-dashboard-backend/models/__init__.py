"""
Database models initialization
"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .user import User, Admin
from .history import ClassificationHistory
from .training import TrainingSession
from .dataset import Dataset, DatasetClass, DatasetImage
from .split_dataset import SplitDataset
