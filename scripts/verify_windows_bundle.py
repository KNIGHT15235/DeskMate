"""Audit and launch the copied Windows bundle outside the source checkout.

The default probe uses Qt offscreen; --platform windows uses the native plugin
for automated window creation, not human visual/tray acceptance. Test roots
are retained for inspection and contain only fake, isolated diagnostic data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile


def require(value, message):
    if not value:
        raise RuntimeError(message)


def audit(bundle):
    from PyInstaller.archive.readers import CArchiveReader
    exe = bundle / "DeskMate.exe"
    data = exe.read_bytes()
    pe_offset = struct.unpack_from("<I", data, 0x3c)[0]
    require(data[pe_offset:pe_offset + 4] == b"PE\0\0", "Not a Windows PE executable")
    require(struct.unpack_from("<H", data, pe_offset + 24 + 68)[0] == 2, "Executable opens a console")
    archive = CArchiveReader(str(exe)).open_embedded_archive("PYZ.pyz")
    require("likecc.desktop.diagnostics" in archive.toc, "Offline probe not frozen")
    require(not any(name.split(".")[0] in {"tests", "pytest", "_pytest"} or name.startswith("test_desktop_")
                    for name in archive.toc), "Test modules included in frozen code")
    files = sorted(p for p in bundle.rglob("*") if p.is_file())
    for path in files:
        relative = path.relative_to(bundle)
        require(not {".likecc", ".git", ".r1-verification", "tests", "__pycache__"}.intersection(relative.parts),
                f"Private/test directory in bundle: {relative}")
        require(path.suffix.lower() not in {".sqlite3", ".jsonl", ".log"} and not path.name.startswith(".env"),
                f"User runtime data in bundle: {relative}")
        require(path.name not in {"config.yaml", "config.local.yaml", "preferences.json"}, f"Private config in bundle: {relative}")
    internal = bundle / "_internal"
    for relative in ("PySide6/plugins/platforms/qwindows.dll", "PySide6/plugins/platforms/qoffscreen.dll",
                     "certifi/cacert.pem", "python312.dll", "likecc/desktop/build-info.json",
                     "likecc/skills/builtins/backend-interview/references/parse_resume.py",
                     "distribution/config.example.yaml", "distribution/LICENSE", "distribution/source-manifest.json",
                     "distribution/licenses/THIRD-PARTY-NOTICES.txt"):
        require((internal / relative).is_file(), f"Missing bundle resource: {relative}")
    require(not any("webengine" in p.name.lower() for p in files), "Unneeded Qt WebEngine payload")
    manifest_bytes = (internal / "distribution/source-manifest.json").read_bytes()
    identity = json.loads((internal / "likecc/desktop/build-info.json").read_text(encoding="utf-8"))
    require(hashlib.sha256(manifest_bytes).hexdigest() == identity["source_manifest_sha256"], "Build manifest identity mismatch")
    for name, digest in identity.get("native_libraries", {}).items():
        require((internal / name).is_file() and hashlib.sha256((internal / name).read_bytes()).hexdigest() == digest,
                f"Missing/mismatched native dependency: {name}")
    return {"bundle": str(bundle), "file_count": len(files), "size_bytes": sum(p.stat().st_size for p in files),
            "exe_bytes": len(data), "exe_sha256": hashlib.sha256(data).hexdigest(), "build": identity}


def verify(bundle, platform):
    root = Path(tempfile.mkdtemp(prefix="deskmate-r8b-bundle-")).resolve()
    require(not root.is_relative_to(bundle.parent.parent), "Probe must run outside checkout")
    copied = root / "独立程序 with spaces"
    shutil.copytree(bundle, copied)
    cwd = root / "empty cwd"
    cwd.mkdir()
    user = root / "user"
    user.mkdir()
    temporary = root / "temp"
    temporary.mkdir()
    # Allow only Windows fundamentals; no PATH, Conda, Python, credentials,
    # config, proxy, Qt plugin path, or private home inherited from the shell.
    env = {name: value for name, value in os.environ.items() if name.upper() in
           {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT", "NUMBER_OF_PROCESSORS"}}
    system = Path(env.get("SystemRoot", env.get("SYSTEMROOT", r"C:\Windows")))
    env.update(PATH=str(system / "System32") + os.pathsep + str(system),
               USERPROFILE=str(user), HOME=str(user), LOCALAPPDATA=str(user / "local"), APPDATA=str(user / "roaming"),
               TEMP=str(temporary), TMP=str(temporary), QT_QPA_PLATFORM=platform)
    checks = []
    workspace = root / "probe 工作区"
    for phase in ("create", "reopen"):
        proc = subprocess.run([str(copied / "DeskMate.exe"), "--offline-check", str(workspace), "--phase", phase],
                              cwd=cwd, env=env, capture_output=True, timeout=120)
        path = workspace / (phase + ".json")
        report = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"error": "No diagnostic report"}
        checks.append(report)
        require(proc.returncode == 0 and report.get("passed"), f"{phase} failed; inspect {root}: {report.get('error')}")
        require(report["frozen"] and report["qt_platform"] == platform, "Probe did not use requested frozen Qt platform")
    require(not any(cwd.iterdir()), "Executable wrote data into its current directory")
    require(not (copied / ".likecc").exists(), "Executable wrote data into program directory")
    return {"probe_root": str(root), "clean_path": env["PATH"], "phases": checks,
            "manual_visual_acceptance": "pending"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--platform", choices=("offscreen", "windows"), default="offscreen")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = audit(args.bundle.resolve())
    if not args.audit_only:
        result["runtime"] = verify(args.bundle.resolve(), args.platform)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in {"build", "runtime"}}, indent=2))
    if "runtime" in result:
        print("Frozen subprocess checks passed:", result["runtime"]["probe_root"])


if __name__ == "__main__":
    main()
