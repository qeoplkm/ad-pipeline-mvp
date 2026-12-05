import sys
import types

# group_scenes does not touch OpenCV. CI installs numpy, scipy, srt and pytest only.
sys.modules.setdefault("cv2", types.ModuleType("cv2"))

from adpipe.config import Config
from adpipe.scenes import group_scenes


def _windows(n, start=0.0, step=2.0):
    return [{"id": f"w{i:03d}", "start": start + i * step, "end": start + i * step + 1.5} for i in range(1, n + 1)]


def test_one_batch_has_no_letter_suffix():
    shots = [(0.0, 30.0)]
    windows = _windows(3)
    batches = group_scenes(shots, windows, Config())
    assert [b["id"] for b in batches] == ["s01"]
    assert batches[0]["window_ids"] == ["w001", "w002", "w003"]


def test_batch_ids_stay_letters_past_z():
    # scene_max_windows is 8, so 27 batches need a 27th suffix. chr(ord('a') + k) named that batch s01{.
    shots = [(0.0, 1000.0)]
    windows = _windows(8 * 27, step=1.6)
    batches = group_scenes(shots, windows, Config(scene_max_windows=8))
    ids = [b["id"] for b in batches]
    assert len(batches) == 27
    assert ids[0] == "s01a" and ids[25] == "s01z" and ids[26] == "s01aa"
    assert all(b["id"].isalnum() for b in batches)
    assert sum(len(b["window_ids"]) for b in batches) == len(windows)
    assert [w["scene_id"] for w in windows[:8]] == ["s01a"] * 8
    assert windows[-1]["scene_id"] == "s01aa"
