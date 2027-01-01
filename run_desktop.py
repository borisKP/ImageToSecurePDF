"""Launch the PySide6 desktop front-end on Windows, macOS or Linux.

macOS users can use the native AppKit bundle as well.  This entry point is
useful for Linux and for running the same front-end from source everywhere.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "windows"))

from app import main  # noqa: E402

raise SystemExit(main())
