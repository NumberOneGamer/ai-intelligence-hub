"""python -m aihbot [run|check]. `check` validates configuration and the database without contacting Telegram."""
import sys
from .config import Config, ConfigError


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "run"
    try:
        cfg = Config.from_env()
        if cmd == "check":
            from .store import open_db
            from .content import ContentService
            c = open_db(cfg.db_path)
            n = ContentService(c).count_tools()
            print(f"config ok; token {'set' if cfg.token else 'NOT set'}; database ok; publishable tools: {n}")
            return 0
        if cmd == "run":
            from .app import run
            return run(cfg)
    except ConfigError as e:
        print(f"configuration error: {e}", file=sys.stderr); return 2
    print("usage: python -m aihbot [run|check]", file=sys.stderr); return 2


if __name__ == "__main__":
    sys.exit(main())
