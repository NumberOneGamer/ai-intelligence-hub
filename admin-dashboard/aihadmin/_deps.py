"""Makes the Phase 3 `aih`, Phase 4/5 `aihbot` and Phase 6 `aihpub` packages importable without installing anything."""
import sys
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parents[1]          # admin-dashboard/
REPO_ROOT = PKG_DIR.parent
for sub in ("publishing", "telegram-bot", "research-engine"):
    p = str(REPO_ROOT / sub)
    if p not in sys.path:
        sys.path.insert(0, p)
