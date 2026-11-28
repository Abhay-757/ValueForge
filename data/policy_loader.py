"""Loader for policy.json store policy data."""
import json
from pathlib import Path
from typing import Dict, Any

HERE = Path(__file__).resolve().parent.parent


def load_policy_dict(json_path: Path = HERE / "policy.json") -> Dict[str, Any]:
    """Loads policy.json and returns dictionary."""
    with open(json_path, encoding="utf-8") as fh:
        return json.load(fh)
