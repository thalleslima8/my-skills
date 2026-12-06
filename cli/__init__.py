"""ai-dev command-line package."""
from pathlib import Path as _Path
import sys as _sys

# In a checkout the runtime library sits in core/scripts. An installed package
# maps it to ai_dev_runtime instead.
_scripts = _Path(__file__).resolve().parents[1] / "core" / "scripts"
if _scripts.is_dir() and str(_scripts) not in _sys.path:
    _sys.path.insert(0, str(_scripts))
