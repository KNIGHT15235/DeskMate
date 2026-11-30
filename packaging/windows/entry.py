"""Native GUI entry; normal Python/CLI entry points remain unchanged."""
from likecc.desktop.bootstrap import main

if __name__ == "__main__":
    raise SystemExit(main())
