"""Inspect an explicitly approved test installation without installing/removing it.

Run the installed EXE directly with a fake profile and Windows-only PATH. Data
snapshots belong to a newly created, marked probe root; no existing user root is
accepted. Reports must stay outside that root. Installer invocation, registry
and shortcut checks remain separate, explicit Windows operations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess

MARKER = "DeskMate installation data probe v1"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def initialize(root):
    require(not root.exists(), "Use a new, nonexistent test data directory")
    root.mkdir(parents=True)
    (root / "installation-probe.txt").write_text(MARKER, encoding="utf-8")


def owned(root):
    marker = root / "installation-probe.txt"
    require(marker.is_file() and marker.read_text(encoding="utf-8") == MARKER,
            "Not an installation test data directory")
    return root.resolve()


def snapshot(root):
    root = owned(root)
    result = {"root": str(root), "files": {}, "sqlite": {}}
    for path in sorted(root.rglob("*")):
        require(path.resolve().is_relative_to(root), "Test data contains an external link")
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        result["files"][name] = {"bytes": path.stat().st_size, "sha256": digest(path)}
        if path.suffix == ".sqlite3":
            wal = path.with_name(path.name + "-wal")
            require(not wal.exists() or wal.stat().st_size == 0, "Close the application before inspecting SQLite")
            # The application is closed. Immutable read avoids creating -shm
            # files or otherwise mutating the evidence we are comparing.
            connection = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
            try:
                integrity = connection.execute("PRAGMA integrity_check").fetchall()
                require(integrity == [("ok",)], f"SQLite integrity failed: {name}")
                counts = {}
                for (table,) in connection.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                    identifier = '"' + table.replace('"', '""') + '"'
                    counts[table] = connection.execute(f"SELECT count(*) FROM {identifier}").fetchone()[0]
                result["sqlite"][name] = {"integrity": "ok", "rows": counts}
            finally:
                connection.close()
    expected = root / "probe 工作区" / "expected.json"
    if expected.exists():
        result["expected_ids"] = json.loads(expected.read_text(encoding="utf-8"))
    return result


def compare(before, after):
    require(before["root"] == after["root"], "Cannot compare different data roots")
    old, new = before["files"], after["files"]
    changes = {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(key for key in old.keys() & new.keys() if old[key] != new[key]),
    }
    return {"passed": not any(changes.values()), "file_count": len(new), **changes}


def run(program, root, phase):
    require(os.name == "nt", "Installed EXE checks require Windows")
    program = program.resolve()
    require(program.name == "DeskMate.exe" and program.is_file(), "Select an installed DeskMate.exe")
    repo = Path(__file__).resolve().parents[1]
    require(not program.is_relative_to(repo), "Run the installed program outside the source checkout")
    require(not root.resolve().is_relative_to(program.parent), "Keep test data outside the program directory")
    if phase == "create":
        initialize(root)
    root = owned(root)
    cwd, profile, temporary = (root / name for name in ("empty cwd", "profile", "temp"))
    for directory in (cwd, profile, temporary):
        directory.mkdir(exist_ok=True)
    env = {name: value for name, value in os.environ.items() if name.upper() in
           {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT", "NUMBER_OF_PROCESSORS"}}
    system = Path(env.get("SystemRoot", env.get("SYSTEMROOT", r"C:\Windows")))
    env.update(PATH=str(system / "System32") + os.pathsep + str(system),
               USERPROFILE=str(profile), HOME=str(profile),
               LOCALAPPDATA=str(profile / "local"), APPDATA=str(profile / "roaming"),
               TEMP=str(temporary), TMP=str(temporary), QT_QPA_PLATFORM="windows")
    probe = root / "probe 工作区"
    proc = subprocess.run([str(program), "--offline-check", str(probe), "--phase", phase],
                          cwd=cwd, env=env, capture_output=True, timeout=120)
    report_path = probe / (phase + ".json")
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    require(proc.returncode == 0 and report.get("passed"), f"Installed {phase} failed: {report}")
    require(report["frozen"] and report["qt_platform"] == "windows", "Not the native frozen Windows application")
    for module in report["modules"].values():
        require(Path(module).resolve().is_relative_to(program.parent), "Module loaded outside installed program")
    require(not any(cwd.iterdir()) and not (program.parent / ".likecc").exists(), "Data written to program/cwd")
    if phase == "create":
        # Created only after the missing-Provider test, never a real credential.
        config = probe / "workspace" / ".likecc" / "config.yaml"
        require(not config.exists(), "Unexpected existing config")
        config.write_text("# Fictional installer retention canary; no credential\nproviders: []\n", encoding="utf-8")
        local = profile / "local" / "DeskMate"
        local.mkdir(parents=True, exist_ok=True)
        (local / "retention-canary.txt").write_text("Fictional local preferences/logs retention canary\n", encoding="utf-8")
    result = snapshot(root)
    result.update(passed=True, program=str(program), exe_sha256=digest(program),
                  clean_path=env["PATH"], runtime=report, manual_visual_acceptance="pending")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "reopen", "snapshot", "compare"))
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--program", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    root = args.data_root.resolve()
    require(not args.report.resolve().is_relative_to(root), "Save reports outside the data being checked")
    if args.action in {"create", "reopen"}:
        require(args.program is not None, "--program is required")
        result = run(args.program, root, args.action)
    else:
        result = snapshot(root)
        if args.action == "compare":
            require(args.baseline is not None, "--baseline is required")
            result["comparison"] = compare(json.loads(args.baseline.read_text(encoding="utf-8")), result)
            result["passed"] = result["comparison"]["passed"]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"report": str(args.report), "files": len(result["files"]),
                      "comparison": result.get("comparison"), "passed": result.get("passed", True)}))
    return 0 if result.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
