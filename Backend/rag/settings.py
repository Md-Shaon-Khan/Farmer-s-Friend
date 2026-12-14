import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
KB_DIR = BACKEND_DIR / "knowledge_base"
LABELS_PATH = Path(__file__).resolve().parent / "labels.json"
CHROMA_DIR = BACKEND_DIR / "data" / "chroma"
COLLECTION = "paddy_knowledge"


def _load_env():
    """Read backend/.env (KEY=value lines) without an extra package."""
    env = BACKEND_DIR / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load_env()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Multilingual, handles Bangla. First run downloads a few GB.
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-m3")
TOP_K = 6
