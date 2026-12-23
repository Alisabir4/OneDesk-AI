"""Reference material carried forward from the earlier OneDesk catalog."""
import json
from pathlib import Path

_data = json.loads(Path(__file__).with_name("reference_data.json").read_text(encoding="utf-8"))
OLD_SERVICES = _data["services"]
OLD_SOURCES = _data["sources"]
URDU_GUIDES = _data["urdu"]
