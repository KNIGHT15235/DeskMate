"""Windowed executable bootstrap with local, bounded diagnostic logging."""
import logging
from logging.handlers import RotatingFileHandler
import os
import sys
import traceback

from .paths import application_data_dir
from .version import build_info


def failure_summary(exc):
    # Configuration/parser exceptions may include API keys. Record frame
    # locations and exception type, never the exception message or local values.
    locations = [f"{frame.filename}:{frame.lineno} in {frame.name}"
                 for frame in traceback.extract_tb(exc.__traceback__)]
    return type(exc).__name__ + "\n" + "\n".join(locations)


def configure_logging():
    directory = application_data_dir() / "logs"
    directory.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(directory / "desktop.log", maxBytes=512 * 1024,
                                  backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.WARNING, handlers=[handler], force=True)
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
    return directory / "desktop.log"


def show_startup_error(message):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, "DeskMate（桌伴）", 0x10)


def main():
    log_path = application_data_dir() / "logs" / "desktop.log"
    try:
        log_path = configure_logging()
        logging.getLogger("deskmate").warning("Starting DeskMate %s", build_info()["version"])
        from PySide6.QtCore import qInstallMessageHandler
        qInstallMessageHandler(lambda kind, context, message: logging.getLogger("qt").warning("%s", message))
        if os.name == "nt":
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DeskMate.Desktop.Preview")
        if "--offline-check" in sys.argv:
            from .diagnostics import main as check
            return check()
        from .__main__ import main as desktop_main
        return desktop_main()
    except Exception as exc:
        logging.getLogger("deskmate").error("Startup failed: %s", failure_summary(exc))
        if "--offline-check" not in sys.argv:
            show_startup_error(f"DeskMate 无法启动（{type(exc).__name__}）。\n诊断日志：{log_path}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
