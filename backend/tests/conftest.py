from __future__ import annotations

import sys
from pathlib import Path
import os


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("MEETMIND_LOAD_DOTENV", "0")
