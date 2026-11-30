"""Create audited build identity, resource icon and third-party notices."""
from __future__ import annotations

import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
import platform
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={ROOT.as_posix()}", *args],
                                   cwd=ROOT, text=True, encoding="utf-8").strip()


def prepare():
    from likecc.desktop.version import DESKTOP_VERSION, WINDOWS_VERSION
    from PySide6.QtCore import QBuffer, QIODevice, Qt
    from PySide6.QtGui import QColor, QImage, QPainter, QFont
    from PySide6.QtWidgets import QApplication
    from PyInstaller.utils.win32.versioninfo import (VSVersionInfo, FixedFileInfo,
        StringFileInfo, StringTable, StringStruct, VarFileInfo, VarStruct)

    target = ROOT / "build/windows/metadata"
    target.mkdir(parents=True, exist_ok=True)
    paths = sorted(p for p in (ROOT / "likecc").rglob("*")
                   if p.is_file() and "__pycache__" not in p.parts and p.suffix not in {".pyc", ".log"})
    paths += [ROOT / p for p in ("pyproject.toml", "uv.lock", "LICENSE", "examples/config.example.yaml",
        "scripts/prepare_windows_build.py", "scripts/build_windows.ps1",
        "packaging/windows/entry.py", "packaging/windows/DeskMate.spec",
        "packaging/windows/requirements-build.in", "packaging/windows/requirements-build.txt")]
    manifest = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    (target / "source-manifest.json").write_bytes(manifest_bytes)
    versions = {d.metadata["Name"]: d.version for d in metadata.distributions()}
    identity = {"version": DESKTOP_VERSION, "windows_version": list(WINDOWS_VERSION),
        "python_package": "likecc", "python_package_version": metadata.version("likecc"),
        "source_revision": git("rev-parse", "HEAD"), "source_dirty": bool(git("status", "--porcelain")),
        "source_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "python": platform.python_version(), "platform": platform.platform(),
        "dependencies": dict(sorted(versions.items(), key=lambda pair: pair[0].lower()))}
    native = Path(sys.base_prefix) / "Library/bin"
    identity["native_libraries"] = {name: hashlib.sha256((native / name).read_bytes()).hexdigest()
        for name in ("ffi.dll", "sqlite3.dll") if (native / name).is_file()}
    interpreter_packages = []
    for record in (Path(sys.base_prefix) / "conda-meta").glob("*.json"):
        package = json.loads(record.read_text(encoding="utf-8"))
        if package.get("name") in {"python", "libffi", "openssl", "sqlite", "bzip2", "xz", "zlib", "libzlib"}:
            interpreter_packages.append(package)
    identity["interpreter_packages"] = [{key: package.get(key) for key in ("name", "version", "build", "license")}
                                        for package in interpreter_packages]
    (target / "build-info.json").write_text(json.dumps(identity, indent=2) + "\n", encoding="utf-8")
    info = VSVersionInfo(ffi=FixedFileInfo(filevers=WINDOWS_VERSION, prodvers=WINDOWS_VERSION,
        mask=0x3f, flags=2, OS=0x40004, fileType=1, subtype=0, date=(0, 0)), kids=[
        StringFileInfo([StringTable("040904B0", [StringStruct(k, v) for k, v in {
            "CompanyName": "DeskMate contributors", "FileDescription": "DeskMate（桌伴）",
            "FileVersion": DESKTOP_VERSION, "InternalName": "DeskMate", "OriginalFilename": "DeskMate.exe",
            "ProductName": "DeskMate（桌伴）", "ProductVersion": DESKTOP_VERSION,
            "Comments": identity["source_revision"] + (" + uncommitted changes" if identity["source_dirty"] else ""),
            "LegalCopyright": "MIT; third-party notices in distribution/licenses"}.items()])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])])])
    (target / "version.txt").write_text(str(info), encoding="utf-8")

    app = QApplication.instance() or QApplication([])
    images = []
    for size in (16, 32, 48, 256):
        img = QImage(size, size, QImage.Format.Format_ARGB32)
        img.fill(Qt.GlobalColor.transparent)
        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#245aa4"))
        painter.drawRoundedRect(0, 0, size, size, size / 5, size / 5)
        font = QFont("Segoe UI")
        font.setPixelSize(round(size * .65))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("white"))
        painter.drawText(img.rect(), Qt.AlignmentFlag.AlignCenter, "D")
        painter.end()
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if not img.save(buffer, "PNG"):
            raise RuntimeError("Qt PNG image writer missing")
        images.append((size, bytes(buffer.data())))
    offset = 6 + 16 * len(images)
    entries = []
    for size, data in images:
        entries.append(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    (target / "DeskMate.ico").write_bytes(struct.pack("<HHH", 0, 1, len(images)) + b"".join(entries) +
                                        b"".join(data for _, data in images))
    licenses = target / "licenses"
    licenses.mkdir(exist_ok=True)
    notices = []
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        notices.append(f"{name} {dist.version}: {dist.metadata.get('License-Expression') or dist.metadata.get('License', 'see included notices')}")
        for entry in dist.files or []:
            if any(part.lower().startswith(("license", "copying", "notice")) for part in entry.parts):
                source = Path(dist.locate_file(entry))
                if source.is_file():
                    destination = licenses / name / Path(*entry.parts)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(source.read_bytes())
    for package in interpreter_packages:
        name = package["name"]
        notices.append(f"Interpreter dependency: {name} {package['version']} ({package.get('build')}); {package.get('license')}")
        cache = package.get("link", {}).get("source")
        source_root = Path(cache) / "info/licenses" if cache else None
        if source_root and source_root.is_dir():
            for source in source_root.rglob("*"):
                if source.is_file():
                    destination = licenses / ("interpreter-" + name) / source.relative_to(source_root)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(source.read_bytes())
        else:
            raise RuntimeError(f"Missing cached interpreter license files: {name}; restore the matching package cache before packaging")
    (licenses / "THIRD-PARTY-NOTICES.txt").write_text("\n\n".join(sorted(notices)) + "\n", encoding="utf-8")
    # CPython itself comes from the selected interpreter, not a wheel.
    for source in (Path(sys.base_prefix) / "LICENSE.txt", Path(sys.base_prefix) / "LICENSE"):
        if source.is_file():
            (licenses / "Python-LICENSE.txt").write_bytes(source.read_bytes())
            break
    print(json.dumps({k: identity[k] for k in ("version", "source_revision", "source_dirty", "source_manifest_sha256")}, indent=2))


if __name__ == "__main__":
    prepare()
