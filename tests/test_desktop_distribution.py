"""Offline diagnostic subprocesses must preserve the actual service contracts."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


def test_diagnostic_create_and_fresh_process_reopen(tmp_path):
    pytest.importorskip("PySide6")
    root = tmp_path / "probe"
    repo = Path(__file__).resolve().parents[1]
    env = dict(os.environ, PYTHONPATH=str(repo), QT_QPA_PLATFORM="offscreen", PYTHONUTF8="1")
    for phase in ("create", "reopen"):
        proc = subprocess.run([sys.executable, "-s", "-B", "-m", "likecc.desktop.diagnostics",
                               "--offline-check", str(root), "--phase", phase],
                              cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
        report = json.loads((root / (phase + ".json")).read_text(encoding="utf-8"))
        assert proc.returncode == 0, report
        assert report["passed"]
        assert report["workspace"] == str(root / "workspace")
    assert "fresh_process_reopen_state_no_model" in report["checks"]
    assert not (tmp_path / ".likecc").exists()


def test_diagnostic_rejects_existing_user_directory(tmp_path):
    from likecc.desktop.diagnostics import main
    private = tmp_path / "personal.md"
    private.write_text("must remain unchanged", encoding="utf-8")
    with pytest.raises(RuntimeError, match="empty diagnostic"):
        main(["--offline-check", str(tmp_path), "--phase", "create"])
    assert list(tmp_path.iterdir()) == [private]
    assert private.read_text(encoding="utf-8") == "must remain unchanged"
