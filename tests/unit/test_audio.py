import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from adpipe.audio import parse_frame_rate, probe_duration, probe_video


def test_parse_frame_rate_reads_integer_and_ntsc_ratios():
    assert parse_frame_rate("25/1") == 25.0
    assert parse_frame_rate("30000/1001") == pytest.approx(29.97002997)
    assert parse_frame_rate("24") == 24.0


def test_parse_frame_rate_rejects_zero_and_unknown_values():
    assert parse_frame_rate("0/0") is None
    assert parse_frame_rate("0/1") is None
    assert parse_frame_rate("N/A") is None
    assert parse_frame_rate("") is None
    assert parse_frame_rate(None) is None
    assert parse_frame_rate("not-a-rate") is None


def _ffprobe_result(payload: dict):
    return SimpleNamespace(stdout=json.dumps(payload), returncode=0)


def test_probe_video_falls_back_when_r_frame_rate_is_zero(monkeypatch, tmp_path: Path):
    payload = {
        "streams": [{
            "width": 1280, "height": 534,
            "r_frame_rate": "0/0", "avg_frame_rate": "24000/1001",
            "duration": "8.0",
        }],
        "format": {"duration": "8.008"},
    }
    monkeypatch.setattr("adpipe.audio.run_cmd", lambda cmd: _ffprobe_result(payload))
    info = probe_video(tmp_path / "clip.mp4")
    assert info["fps"] == pytest.approx(23.976023976)
    assert info["duration"] == 8.008
    assert info["width"] == 1280 and info["height"] == 534


def test_probe_video_uses_25_fps_when_both_rates_are_unusable(monkeypatch, tmp_path: Path):
    payload = {
        "streams": [{"width": 640, "height": 360, "r_frame_rate": "0/0", "avg_frame_rate": "0/0"}],
        "format": {"duration": "3.5"},
    }
    monkeypatch.setattr("adpipe.audio.run_cmd", lambda cmd: _ffprobe_result(payload))
    assert probe_video(tmp_path / "clip.mp4")["fps"] == 25.0


def test_probe_video_reads_stream_duration_when_format_duration_is_missing(monkeypatch, tmp_path: Path):
    payload = {
        "streams": [{
            "width": 320, "height": 240,
            "r_frame_rate": "25/1", "avg_frame_rate": "25/1",
            "duration": "1.000000",
        }],
        "format": {},
    }
    monkeypatch.setattr("adpipe.audio.run_cmd", lambda cmd: _ffprobe_result(payload))
    assert probe_video(tmp_path / "raw.h264")["duration"] == 1.0
    assert probe_duration(tmp_path / "raw.h264") == 1.0


def test_probe_video_errors_when_duration_is_missing(monkeypatch, tmp_path: Path):
    payload = {
        "streams": [{"width": 320, "height": 240, "r_frame_rate": "25/1"}],
        "format": {"duration": "N/A"},
    }
    monkeypatch.setattr("adpipe.audio.run_cmd", lambda cmd: _ffprobe_result(payload))
    with pytest.raises(RuntimeError, match="duration"):
        probe_video(tmp_path / "clip.mp4")
