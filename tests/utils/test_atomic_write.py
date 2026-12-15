import json

import pytest

from minisweagent.utils.atomic_write import atomic_write_text


def test_atomic_write_replaces_checkpoint(tmp_path):
    path = tmp_path / "nested" / "trajectory.json"
    atomic_write_text(path, '{"step": 1}')
    atomic_write_text(path, '{"step": 2}')
    assert json.loads(path.read_text(encoding="utf-8")) == {"step": 2}
    assert list(path.parent.iterdir()) == [path]


def test_atomic_write_preserves_checkpoint_on_write_failure(tmp_path):
    path = tmp_path / "trajectory.json"
    atomic_write_text(path, "previous checkpoint")
    with pytest.raises(UnicodeEncodeError):
        atomic_write_text(path, "\ud800")
    assert path.read_text(encoding="utf-8") == "previous checkpoint"
    assert list(tmp_path.iterdir()) == [path]


def test_atomic_write_cleans_up_on_replace_failure(tmp_path):
    path = tmp_path / "trajectory.json"
    path.mkdir()
    with pytest.raises(OSError):
        atomic_write_text(path, "new checkpoint")
    assert path.is_dir()
    assert list(tmp_path.iterdir()) == [path]
