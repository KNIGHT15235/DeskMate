"""Data retention evidence must detect loss and reject real, unmarked data."""
import importlib.util
from pathlib import Path
import sqlite3

import pytest

spec = importlib.util.spec_from_file_location("installation_probe", Path(__file__).resolve().parents[1] /
                                            "scripts" / "verify_windows_installation.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_existing_user_directory_is_never_adopted(tmp_path):
    personal = tmp_path / "personal.md"
    personal.write_text("keep", encoding="utf-8")
    with pytest.raises(RuntimeError, match="nonexistent"):
        probe.initialize(tmp_path)
    with pytest.raises(RuntimeError, match="Not an installation"):
        probe.snapshot(tmp_path)
    assert list(tmp_path.iterdir()) == [personal]
    assert personal.read_text(encoding="utf-8") == "keep"


def test_snapshot_checks_sqlite_without_writing_and_detects_data_loss(tmp_path):
    root = tmp_path / "test data"
    probe.initialize(root)
    database = root / "tasks.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE tasks (id TEXT PRIMARY KEY)")
        connection.execute("INSERT INTO tasks VALUES ('same-task')")
    connection.close()
    before_bytes = database.read_bytes()
    artifact = root / "result.md"
    artifact.write_text("first", encoding="utf-8")
    before = probe.snapshot(root)
    assert before["sqlite"]["tasks.sqlite3"] == {"integrity": "ok", "rows": {"tasks": 1}}
    assert database.read_bytes() == before_bytes
    assert probe.compare(before, probe.snapshot(root))["passed"]
    artifact.write_text("changed", encoding="utf-8")
    assert probe.compare(before, probe.snapshot(root))["changed"] == ["result.md"]
    artifact.unlink()
    assert probe.compare(before, probe.snapshot(root))["removed"] == ["result.md"]
    (root / "unexpected.md").write_text("extra", encoding="utf-8")
    assert probe.compare(before, probe.snapshot(root))["added"] == ["unexpected.md"]
