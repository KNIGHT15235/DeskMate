from pathlib import Path
import sys

import pytest
pytest.importorskip("PySide6")

from likecc.desktop import __main__ as entry
from likecc.desktop.controller import DesktopOptions
from likecc.desktop.paths import WorkspacePreferences
from likecc.desktop.startup import WorkspaceDialog
from test_desktop_window import qtapp


@pytest.mark.parametrize("frozen,arguments,expected", [
    (False, [], "."), (False, ["--work-dir", "chosen"], "chosen"),
    (True, ["--work-dir", "chosen"], "chosen"), (True, ["--demo"], ".")])
def test_entry_preserves_explicit_source_and_demo_paths(qtapp, monkeypatch, frozen, arguments, expected):
    calls = []
    original = Path.cwd()
    monkeypatch.setattr(sys, "frozen", frozen, raising=False)
    monkeypatch.setattr(sys, "argv", ["deskmate", *arguments])
    monkeypatch.setattr("likecc.desktop.application.launch", lambda options, **kw: calls.append((options, kw)) or 0)
    monkeypatch.setattr("likecc.desktop.startup.choose_workspace", lambda *_: pytest.fail("unexpected picker"))
    assert entry.main() == 0
    assert calls[0][0].work_dir == expected and Path.cwd() == original
    assert bool(calls[0][1]) is frozen


@pytest.mark.parametrize("choice", [None, DesktopOptions(demo=True)])
def test_frozen_default_requires_choice_before_starting_a_controller(qtapp, monkeypatch, choice):
    calls = []
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "argv", ["DeskMate.exe"])
    monkeypatch.setattr("likecc.desktop.startup.choose_workspace", lambda *_: choice)
    monkeypatch.setattr("likecc.desktop.application.launch", lambda options, **kw: calls.append(options) or 0)
    assert entry.main() == 0
    assert calls == ([] if choice is None else [choice])


def test_picker_creates_only_the_explicit_workspace_and_preserves_recent_on_demo(qtapp, tmp_path):
    prefs = WorkspacePreferences(tmp_path / "preferences")
    selected = tmp_path / "chosen"
    dialog = WorkspaceDialog(prefs)
    try:
        assert not selected.exists() and not prefs.path.exists()
        dialog.path.setText(str(selected))
        dialog.create.click()
        assert dialog.choice.work_dir == str(selected.resolve())
        assert selected.is_dir() and not list(selected.iterdir())
        assert prefs.recent() == str(selected.resolve())
    finally:
        dialog.deleteLater()
    dialog = WorkspaceDialog(prefs)
    try:
        assert dialog.path.text() == str(selected.resolve())
        dialog.demo.click()
        assert dialog.choice.demo and prefs.recent() == str(selected.resolve())
    finally:
        dialog.deleteLater()


def test_picker_rejects_relative_or_program_directory(qtapp, tmp_path, monkeypatch):
    monkeypatch.setattr("likecc.desktop.paths.protected_directories", lambda: [tmp_path.resolve()])
    dialog = WorkspaceDialog(WorkspacePreferences(tmp_path / "prefs"))
    try:
        for value in (".", str(tmp_path / "bad")):
            dialog.path.setText(value)
            dialog.create.click()
            assert dialog.choice is None
            assert "无法" in dialog.notice.text()
        assert not (tmp_path / "bad").exists()
    finally:
        dialog.deleteLater()


def test_preference_write_failure_does_not_block_explicit_workspace(qtapp, tmp_path, monkeypatch):
    prefs = WorkspacePreferences(tmp_path / "prefs")

    def unavailable(*_):
        raise PermissionError("preferences directory is read-only")

    monkeypatch.setattr(prefs, "remember", unavailable)
    dialog = WorkspaceDialog(prefs)
    try:
        dialog.path.setText(str(tmp_path))
        dialog.open.click()
        assert dialog.choice.work_dir == str(tmp_path.resolve())
        assert not prefs.path.exists()
    finally:
        dialog.deleteLater()


def test_settings_provider_example_resolves_environment_key(qtapp, tmp_path, monkeypatch):
    """Copying the displayed YAML must follow the real Provider key contract."""
    from likecc.config import load_config
    from likecc.desktop.controller import DesktopController
    from likecc.desktop.window import ChatWindow

    options = DesktopOptions(demo=True)
    controller = DesktopController(options)
    window = ChatWindow(controller, options)
    try:
        text = window.configuration_help.content.toPlainText()
        yaml = "providers:\n" + text.split("providers:\n", 1)[1].split("\n\n", 1)[0] + "\n"
        path = tmp_path / "example.yaml"
        path.write_text(yaml, encoding="utf-8")
        monkeypatch.setenv("OPENAI_API_KEY", "offline-config-canary")
        provider = load_config(path).providers[0]
        assert provider.resolve_api_key() == "offline-config-canary"
        monkeypatch.delenv("OPENAI_API_KEY")
        assert provider.resolve_api_key() == ""
    finally:
        window.timer.stop()
        controller.request_close()
        assert controller.wait_closed()
        window.hide()
        window.deleteLater()
