# DaunPadi - Flask Web Dashboard + Backend

Aplikasi web dashboard admin dan backend API untuk klasifikasi penyakit daun padi.

## Fitur

### Admin Dashboard
- **Dashboard** - Statistik users, klasifikasi, dan training
- **User Management** - Kelola pengguna aplikasi mobile
- **Training** - Training model ML langsung dari web
- **History** - Riwayat semua klasifikasi
- **Settings** - Pengaturan profil admin

### Backend API
- Auth (Register, Login, Google OAuth, JWT Refresh)
- Classification History (CRUD)
- Image Upload & Serving

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup Database
Buat database MySQL:
```sql
CREATE DATABASE daunpadi_db;
```

### 3. Environment Variables (Optional)
Buat file `.env`:
```env
FLASK_ENV=development
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret
DATABASE_URL=mysql+pymysql://user:pass@localhost/daunpadi_db
```

### 4. Initialize Database
```bash
flask init-db
flask seed-admin
```

### 5. Run Server
```bash
python app.py
```

Atau production dengan Gunicorn:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Default Admin
- Email: `admin@daunpadi.com`
- Password: `admin123`

## API Endpoints

### Auth
- `POST /api/auth/register` - Register user baru
- `POST /api/auth/login` - Login user
- `POST /api/auth/google` - Login dengan Google
- `POST /api/auth/refresh` - Refresh JWT token
- `GET /api/auth/me` - Get current user
- `PUT /api/auth/update-profile` - Update profile
- `PUT /api/auth/change-password` - Change password

### History
- `GET /api/history` - Get user histories
- `POST /api/history` - Save classification
- `DELETE /api/history/<id>` - Delete single history
- `DELETE /api/history` - Clear all histories

### Upload
- `POST /api/upload/image` - Upload image for classification

## Structure
```
flask-web-dashboard-backend/
├── app.py                 # Main application
├── config.py              # Configuration
├── requirements.txt       # Dependencies
├── models/
│   ├── __init__.py       # DB init
│   ├── user.py           # User & Admin models
│   ├── history.py        # Classification history
│   └── training.py       # Training session
├── routes/
│   ├── __init__.py       # Blueprint definitions
│   ├── api_routes.py     # Flutter API endpoints
│   └── admin_routes.py   # Admin web routes
├── templates/
│   ├── base.html         # Base layout
│   ├── login.html        # Admin login
│   └── admin/
│       ├── dashboard.html
│       ├── users.html
│       ├── user_detail.html
│       ├── training.html
│       ├── training_detail.html
│       ├── history.html
│       └── settings.html
├── uploads/               # Uploaded images
└── models_output/         # Trained models
```
