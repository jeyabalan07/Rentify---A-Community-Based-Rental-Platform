import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / 'database'
UPLOAD_DIR = BASE_DIR / 'static' / 'uploads' / 'item_images'


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-change-in-production'
    DATABASE_DIR = BASE_DIR / 'database'
    UPLOAD_DIR = BASE_DIR / 'static' / 'uploads' / 'item_images'
    # SQLite database (file: database/rental.db)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or ('sqlite:///' + str(BASE_DIR / 'database' / 'rental.db'))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB max upload for images
