import json
from pathlib import Path

import pytest

from likecc.desktop.paths import WorkspacePreferences, workspace_path


def test_preferences_are_atomic_and_contain_only_workspace(tmp_path, monkeypatch):
    workspace = tmp_path / "personal"
    workspace.mkdir()
    prefs = WorkspacePreferences(tmp_path / "settings")
    prefs.remember(str(workspace))
    before = prefs.path.read_bytes()
    assert json.loads(before) == {"schema": 1, "last_workspace": str(workspace.resolve())}
    assert prefs.recent() == str(workspace.resolve())
    monkeypatch.setattr("likecc.desktop.paths.os.replace", lambda *_: (_ for _ in ()).throw(OSError("locked")))
    with pytest.raises(OSError):
        prefs.remember(str(workspace))
    assert prefs.path.read_bytes() == before and not list(prefs.directory.glob("*.tmp"))


@pytest.mark.parametrize("contents", ["bad json", "[]", '{"schema": 2}',
    '{"schema": 1, "last_workspace": "."}', '{"schema": 1, "last_workspace": null}', "x" * 16385])
def test_invalid_preferences_do_not_become_cwd_or_modify_data(tmp_path, contents):
    prefs = WorkspacePreferences(tmp_path)
    prefs.path.write_text(contents, encoding="utf-8")
    assert prefs.recent() is None
    assert prefs.path.read_text(encoding="utf-8") == contents


def test_frozen_default_rejects_install_resources_and_system_directories(tmp_path, monkeypatch):
    import sys
    program, resources, system, personal = [tmp_path / name for name in ("app", "unpacked", "system", "personal")]
    for path in (program, resources, system, personal):
        path.mkdir()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(program / "DeskMate.exe"))
    monkeypatch.setattr(sys, "_MEIPASS", str(resources), raising=False)
    monkeypatch.setenv("WINDIR", str(system))
    for root in (program, resources, system):
        with pytest.raises(ValueError):
            workspace_path(str(root / "workspace"), must_exist=False)
    assert workspace_path(str(personal)) == personal.resolve()
    with pytest.raises(ValueError):
        workspace_path(".")
    prefs = WorkspacePreferences(tmp_path / "prefs")
    prefs.remember(str(personal))
    personal.rmdir()
    assert prefs.recent() is None


def test_bootstrap_failure_report_does_not_log_exception_contents():
    from likecc.desktop.bootstrap import failure_summary
    try:
        raise ValueError("secret-api-key-canary")
    except ValueError as exc:
        report = failure_summary(exc)
    assert "ValueError" in report and "test_desktop_paths.py" in report
    assert "secret-api-key-canary" not in report
