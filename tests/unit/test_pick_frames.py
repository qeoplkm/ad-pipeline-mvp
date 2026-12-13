"""Unit tests for adpipe.scenes.pick_frame_times.

pick_frame_times picks n keyframe times from a window, spread across the shots
that overlap with the window, allocating frames proportionally to shot duration.
"""
import sys
import types

# pick_frame_times uses only overlaps from util; stub cv2 so the import succeeds without OpenCV
sys.modules.setdefault("cv2", types.ModuleType("cv2"))

from adpipe.scenes import pick_frame_times


def _window(start: float, end: float) -> dict:
    return {"start": start, "end": end}


def test_single_shot_window_spreads_frames_evenly():
    """A window that spans exactly one shot gets frames at 1/8, 3/8, 5/8, 7/8 of the duration."""
    w = _window(10.0, 18.0)
    shots = [(0.0, 10.0), (10.0, 18.0), (18.0, 30.0)]
    frames = pick_frame_times(w, shots, n=4)
    assert len(frames) == 4
    assert all(f["shot"] == 1 for f in frames)
    times = [f["t"] for f in frames]
    assert times == [11.0, 13.0, 15.0, 17.0]


def test_two_equal_shots_get_two_frames_each():
    """A window spanning two equal-length shots allocates 2 frames per shot."""
    w = _window(0.0, 10.0)
    shots = [(0.0, 5.0), (5.0, 10.0)]
    frames = pick_frame_times(w, shots, n=4)
    assert len(frames) == 4
    shot_counts = {0: 0, 1: 0}
    for f in frames:
        shot_counts[f["shot"]] += 1
    assert shot_counts[0] == 2
    assert shot_counts[1] == 2


def test_one_long_shot_gets_more_frames():
    """A longer shot in the window gets proportionally more frames."""
    w = _window(0.0, 15.0)
    shots = [(0.0, 12.0), (12.0, 15.0)]  # 12s vs 3s -> 80% vs 20%
    frames = pick_frame_times(w, shots, n=4)
    assert len(frames) == 4
    shot_counts = {0: 0, 1: 0}
    for f in frames:
        shot_counts[f["shot"]] += 1
    assert shot_counts[0] == 3
    assert shot_counts[1] == 1


def test_window_partial_overlap_with_shot():
    """A window that only partially overlaps a shot uses only the overlapping portion."""
    w = _window(5.0, 15.0)
    shots = [(0.0, 10.0), (10.0, 20.0)]
    frames = pick_frame_times(w, shots, n=4)
    assert len(frames) == 4
    times = [f["t"] for f in frames]
    assert all(5.0 <= t <= 15.0 for t in times)
    assert min(times) > 5.0
    assert max(times) < 15.0


def test_no_overlapping_shots_uses_window_as_fallback():
    """When no shot overlaps the window by >0.05s, the whole window is used."""
    w = _window(100.0, 108.0)
    shots = [(0.0, 50.0), (50.0, 100.0)]  # no overlap with window
    frames = pick_frame_times(w, shots, n=4)
    assert len(frames) == 4
    assert all(f["shot"] == -1 for f in frames)
    times = [f["t"] for f in frames]
    assert all(100.0 <= t <= 108.0 for t in times)


def test_more_shots_than_frames_keeps_longest():
    """When there are more shots than frames requested, only the longest shots are kept."""
    w = _window(0.0, 20.0)
    shots = [(0.0, 2.0), (2.0, 10.0), (10.0, 15.0), (15.0, 16.0), (16.0, 20.0)]
    frames = pick_frame_times(w, shots, n=4)
    assert len(frames) == 4
    shots_used = set(f["shot"] for f in frames)
    assert 1 in shots_used
    assert 2 in shots_used


def test_frames_sorted_by_time():
    """Returned frames are always sorted by time, regardless of shot allocation order."""
    w = _window(0.0, 20.0)
    shots = [(0.0, 5.0), (5.0, 10.0), (10.0, 20.0)]
    frames = pick_frame_times(w, shots, n=4)
    times = [f["t"] for f in frames]
    assert times == sorted(times)


def test_tiny_overlap_is_ignored():
    """Shots with overlap <= 0.05s are not considered."""
    w = _window(10.0, 18.0)
    shots = [(0.0, 10.03), (10.03, 18.0)]  # first shot overlaps by only 0.03s
    frames = pick_frame_times(w, shots, n=4)
    assert len(frames) == 4
    assert all(f["shot"] == 1 for f in frames)


def test_custom_frame_count():
    """n parameter controls the number of frames returned."""
    w = _window(0.0, 10.0)
    shots = [(0.0, 10.0)]
    frames_2 = pick_frame_times(w, shots, n=2)
    frames_6 = pick_frame_times(w, shots, n=6)
    assert len(frames_2) == 2
    assert len(frames_6) == 6
