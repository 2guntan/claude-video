"""Contact-sheet (grid triage) mode: parse_grid and make_contact_sheets."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import frames


def test_parse_grid_valid():
    assert frames.parse_grid("3x3") == (3, 3)
    assert frames.parse_grid("4X2") == (4, 2)
    assert frames.parse_grid(None) is None
    assert frames.parse_grid("") is None


def test_parse_grid_invalid():
    for bad in ("3", "3x", "x3", "0x3", "1x1", "3x3x3"):
        with pytest.raises(SystemExit):
            frames.parse_grid(bad)


def _sheet_dims(path: str) -> tuple[int, int]:
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
        capture_output=True, text=True,
    )
    w, h = result.stdout.strip().split(",")
    return int(w), int(h)


def test_contact_sheets_tile_and_paginate(cut_clip: Path, tmp_path: Path):
    out, _ = frames.extract_keyframes(str(cut_clip), tmp_path / "f", max_frames=8)
    assert len(out) >= 5
    sheets, meta = frames.make_contact_sheets(out, tmp_path / "f", grid=(2, 2), tile_width=160)
    expected = (len(out) + 3) // 4
    assert meta["sheet_count"] == expected == len(sheets)
    assert meta["grid"] == "2x2"
    for sheet in sheets:
        assert Path(sheet["path"]).exists()
        assert sheet["start"] <= sheet["end"]
        assert 1 <= len(sheet["cells"]) <= 4
    # A full 2x2 sheet is ~2 tiles wide (plus padding).
    w, _ = _sheet_dims(sheets[0]["path"])
    assert w >= 2 * 160


def test_contact_sheets_empty_input(tmp_path: Path):
    sheets, meta = frames.make_contact_sheets([], tmp_path / "f", grid=(3, 3))
    assert sheets == []
    assert meta["sheet_count"] == 0
