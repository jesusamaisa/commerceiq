"""Write study results as JSON."""

import json
from pathlib import Path
from typing import Any

from commerceiq.config import get_settings


def _rounded(value: Any) -> Any:
    """Round floats: digits beyond the sixth change between runs and mean nothing."""
    if isinstance(value, float):
        return round(value, 6)
    if isinstance(value, dict):
        return {key: _rounded(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_rounded(item) for item in value]
    return value


def save_report(name: str, report: dict) -> Path:
    """Save `report` as `reports/<name>.json` and return the path."""
    folder = get_settings().report_dir
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.json"
    path.write_text(json.dumps(_rounded(report), indent=2) + "\n", encoding="utf-8", newline="\n")
    return path
