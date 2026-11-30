"""Makes the Phase 3 research engine package `aih` importable without installing anything."""
import sys
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2] / "research-engine"
REPO_ROOT = ENGINE_DIR.parent
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))
