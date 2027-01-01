# PyInstaller spec for the Windows/Linux PySide6 front-end.
from pathlib import Path
spec_dir = Path(SPECPATH).resolve()
if spec_dir.is_file():
    spec_dir = spec_dir.parent
root = spec_dir.parent
helper = root / "windows" / "imgtopdf-helper.exe"
binaries = [(str(helper), ".")] if helper.exists() else []

a = Analysis(
    [str(root / "run_desktop.py")],
    pathex=[str(root), str(root / "windows")],
    binaries=binaries,
    datas=[
        (str(root / "shared" / "messages.json"), "shared"),
        (str(root / "VERSION"), "."),
        (str(root / "assets" / "ImageToSecurePDF.ico"), "assets"),
    ],
    hiddenimports=[],
    hookspath=[], runtime_hooks=[], excludes=[], noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="ImageToSecurePDF", icon=str(root / "assets" / "ImageToSecurePDF.ico"),
    debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
)
