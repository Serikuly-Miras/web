import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
TEMPLATES = ROOT / "templates"
GALLERY = Path(os.environ.get("GALLERY", STATIC / "gallery"))
