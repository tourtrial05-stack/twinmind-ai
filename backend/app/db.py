import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def get_engine(url: str | None = None):
    url = url or os.getenv("DATABASE_URL") or f"sqlite:///{ROOT / 'data' / 'twinmind.db'}"
    # Resolve relative SQLite paths against the project root, not the current folder.
    if url.startswith("sqlite:///data/"):
        url = f"sqlite:///{ROOT / url.removeprefix('sqlite:///')}"
    return create_engine(url)
