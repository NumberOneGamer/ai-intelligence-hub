"""Makes the Phase 3 engine package `aih` and the Phase 4/5 bot package `aihbot` importable without installing anything."""
import sys
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parents[1]          # publishing/
REPO_ROOT = PKG_DIR.parent
BOT_DIR = REPO_ROOT / "telegram-bot"
ENGINE_DIR = REPO_ROOT / "research-engine"
for p in (str(BOT_DIR), str(ENGINE_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)
