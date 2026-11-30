"""Loads the per-package test helpers under unique names (their file names clash) and fixes sys.path."""
import importlib.util, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
for s in ("research-engine", "telegram-bot", "publishing", "admin-dashboard"):
    if str(ROOT / s) not in sys.path:
        sys.path.append(str(ROOT / s))


def load(name, rel):
    """Import ROOT/rel as module `name`, with that tests directory on sys.path while it executes."""
    d = str((ROOT / rel).parent)
    sys.path.insert(0, d)
    try:
        spec = importlib.util.spec_from_file_location(name, ROOT / rel)
        m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    finally:
        sys.path.remove(d)
    return m
