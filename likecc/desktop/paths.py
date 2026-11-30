"""Installation preferences are separate from unchanged workspace-owned data."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import uuid


def application_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) if base and Path(base).is_absolute() else Path.home() / "AppData" / "Local"
    return root / "DeskMate"


def protected_directories() -> list[Path]:
    paths = [Path(value).resolve() for key in ("ProgramFiles", "ProgramFiles(x86)", "WINDIR")
             if (value := os.environ.get(key))]
    if getattr(sys, "frozen", False):
        paths.append(Path(sys.executable).resolve().parent)
        if getattr(sys, "_MEIPASS", None):
            paths.append(Path(sys._MEIPASS).resolve())
    return paths


def workspace_path(value: str, *, must_exist: bool = True) -> Path:
    path = Path(value).expanduser()
    if not value.strip() or not path.is_absolute():
        raise ValueError("请选择工作区的完整路径")
    path = path.resolve()
    if path == Path(path.anchor) or any(path.is_relative_to(root) for root in protected_directories()):
        raise ValueError("请选择个人资料目录，不要使用系统目录或 DeskMate 程序目录")
    if (must_exist and not path.is_dir()) or (path.exists() and not path.is_dir()):
        raise ValueError("工作区目录不存在或不是文件夹")
    return path


class WorkspacePreferences:
    def __init__(self, directory: Path | None = None):
        self.directory = directory if directory is not None else application_data_dir()
        self.path = self.directory / "preferences.json"

    def recent(self) -> str | None:
        try:
            if self.path.stat().st_size > 16384:
                return None
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("schema") != 1:
                return None
            return str(workspace_path(data["last_workspace"]))
        except (OSError, ValueError, TypeError, KeyError, RuntimeError):
            return None

    def remember(self, value: str) -> None:
        workspace = str(workspace_path(value))
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = self.directory / (".preferences-" + uuid.uuid4().hex + ".tmp")
        try:
            temporary.write_text(json.dumps({"schema": 1, "last_workspace": workspace},
                                           ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)
