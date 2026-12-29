import json
import sys
from pathlib import Path

import pytest

from run import load_characters, parse_args


def test_omitted_cast_list_is_empty():
    assert load_characters(None) == []
    assert load_characters("") == []


def test_cli_does_not_default_to_tears_of_steel_cast(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["run.py", "--video", "clip.mp4"])
    args = parse_args()
    assert args.characters is None
    assert load_characters(args.characters) == []


def test_example_cast_list_still_loads():
    names = [c["name"] for c in load_characters(str(Path(__file__).resolve().parents[2] / "characters.json"))]
    assert names == ["Thom", "Celia", "Barley"]


def test_cast_list_accepts_a_bare_array(tmp_path: Path):
    p = tmp_path / "cast.json"
    p.write_text(json.dumps([
        {"name": "Ada", "description": "red coat"},
        {"description": "no name"},
        "skip",
    ]), encoding="utf-8")
    assert load_characters(str(p)) == [{"name": "Ada", "description": "red coat"}]


def test_missing_cast_list_exits(tmp_path: Path):
    missing = tmp_path / "missing.json"
    with pytest.raises(SystemExit, match="characters file not found"):
        load_characters(str(missing))
