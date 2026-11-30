"""Tests that translations are generated and complete."""

import importlib.util
import json
from pathlib import Path
import re
from typing import Any

import pytest

ROOT = Path(__file__).parents[1]
TRANSLATIONS = ROOT / "custom_components" / "pge_dystrybucja_outages" / "translations"


def flatten(tree: dict[str, Any], prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for key, value in tree.items():
        if isinstance(value, dict):
            flat |= flatten(value, f"{prefix}{key}.")
        else:
            flat[f"{prefix}{key}"] = value
    return flat


def test_generated_files_are_current(monkeypatch: pytest.MonkeyPatch) -> None:
    spec = importlib.util.spec_from_file_location(
        "translations_script", ROOT / "scripts" / "translations.py"
    )
    assert spec
    assert spec.loader
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    monkeypatch.setattr("sys.argv", ["translations.py", "--check"])
    assert script.main() == 0


def test_polish_matches_english() -> None:
    english = flatten(json.loads((TRANSLATIONS / "en.json").read_text()))
    polish = flatten(json.loads((TRANSLATIONS / "pl.json").read_text()))
    assert english.keys() == polish.keys()
    for key, text in english.items():
        placeholders = set(re.findall(r"{(\w+)}", text))
        assert placeholders == set(re.findall(r"{(\w+)}", polish[key])), key
