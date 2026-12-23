
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only")

    # PostgreSQL untuk Vercel, SQLite untuk lokal
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'database' / 'database.db'}"
    )

    MAX_CONTENT_LENGTH = 1_000_000

    # Konfigurasi AI
    AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini").strip().lower()
    AI_API_KEY = os.getenv("AI_API_KEY", "")
    DEFAULT_AI_MODEL = "gemini-3.8-flash"
    AI_MODEL = os.getenv("AI_MODEL", DEFAULT_AI_MODEL)
    AI_BASE_URL = os.getenv("AI_BASE_URL", "")
    AI_TIMEOUT = int(os.getenv("AI_TIMEOUT", "90"))

    MAX_SIMULATIONS = 100_000
