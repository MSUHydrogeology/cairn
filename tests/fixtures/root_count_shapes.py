"""Known positive for the parent-counting check: one shape of each kind."""

import os
from pathlib import Path

BY_INDEX = Path(__file__).resolve().parents[2]
BY_ATTRIBUTE = Path(__file__).resolve().parent.parent
BY_DIRNAME = os.path.dirname(os.path.dirname(__file__))
