"""
Script untuk reset database DaunPadi
Jalankan: python reset_db.py
"""

from app import app, db
from models.user import User, Admin
from models.history import ClassificationHistory
from models.training import TrainingSession

def reset_database():
    with app.app_context():
        print("Menghapus semua tabel...")
        db.drop_all()
        
        print("Membuat tabel baru...")
        db.create_all()
        
        print("Membuat admin default...")
        admin = Admin(
            email='admin@daunpadi.com',
            full_name='Administrator'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        
        print("\n✓ Database berhasil di-reset!")
        print("✓ Admin default: admin@daunpadi.com / admin123")

if __name__ == '__main__':
    reset_database()
