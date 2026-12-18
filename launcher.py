"""Launcher for the RT desktop panel."""

import sys
from pathlib import Path

src_dir = Path(__file__).parent / "src"
if src_dir.exists():
    sys.path.insert(0, str(src_dir))

from rt.app.main import main

if __name__ == "__main__":
    main()
