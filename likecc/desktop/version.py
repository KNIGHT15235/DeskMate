"""Desktop preview identity; the Python distribution remains likecc 0.2.0."""
import json
from importlib.resources import files

DESKTOP_VERSION = "0.8.0-preview.1"
WINDOWS_VERSION = (0, 8, 0, 1)


def build_info():
    try:
        return json.loads(files("likecc.desktop").joinpath("build-info.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ModuleNotFoundError):
        return {"version": DESKTOP_VERSION, "source_revision": None, "source_dirty": True}
