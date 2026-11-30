# Run through scripts/build_windows.ps1 after metadata generation.
from pathlib import Path
from importlib.metadata import distribution
import sys
from PyInstaller.utils.hooks import collect_data_files

root = Path(SPECPATH).resolve().parents[1]
assets = root / "build/windows/metadata"
# A venv based on Conda does not inherit conda-meta for PyInstaller's DLL
# discovery. These stdlib dependencies must travel with _ctypes/_sqlite3.
native = Path(sys.base_prefix) / "Library/bin"
binaries = [(str(native / name), ".") for name in ("ffi.dll", "sqlite3.dll") if (native / name).is_file()]
datas = collect_data_files("likecc", includes=["**/*.md", "**/*.json", "*.tcss"])
# This Skill loads its implementation by file location, outside Python imports.
reference = root / "likecc/skills/builtins/backend-interview/references/parse_resume.py"
datas += [(str(reference), "likecc/skills/builtins/backend-interview/references")]
datas += [(str(assets / "build-info.json"), "likecc/desktop"),
          (str(assets / "source-manifest.json"), "distribution"),
          (str(assets / "licenses"), "distribution/licenses"),
          (str(root / "LICENSE"), "distribution"),
          (str(root / "examples/config.example.yaml"), "distribution")]
# Editable-install bookkeeping contains local checkout/cache paths. Only
# portable distribution metadata belongs in the frozen application.
package = distribution("likecc")
for item in package.files or []:
    if item.name in {"METADATA", "WHEEL", "entry_points.txt"} and item.parent.name.endswith(".dist-info"):
        datas.append((str(package.locate_file(item)), str(item.parent)))
a = Analysis([str(root / "packaging/windows/entry.py")], pathex=[str(root)],
    binaries=binaries, datas=datas,
    hiddenimports=["likecc.agents.builtins", "likecc.skills.builtins", "anyio._backends._asyncio"],
    hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=["pytest", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "tkinter"],
    noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="DeskMate", debug=False,
    bootloader_ignore_signals=False, strip=False, upx=False, console=False,
    icon=str(assets / "DeskMate.ico"), version=str(assets / "version.txt"))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="DeskMate")
