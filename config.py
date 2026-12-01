import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-before-deployment")
    DATABASE = os.environ.get("DATABASE_PATH", str(ROOT / "database" / "access_ai.db"))
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", str(ROOT / "uploads"))
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024
    ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}
