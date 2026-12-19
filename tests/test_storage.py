import json

import pytest

from pm_cli.errors import StorageError
from pm_cli.storage import JsonStorage


def test_missing_file_loads_as_empty(data_file):
    assert JsonStorage(data_file).load() == {"users": [], "projects": []}


def test_empty_file_loads_as_empty(data_file):
    data_file.write_text("   ")
    assert JsonStorage(data_file).load() == {"users": [], "projects": []}


def test_save_then_load_round_trip(data_file):
    storage = JsonStorage(data_file)
    payload = {"users": [{"name": "Alex"}], "projects": []}
    storage.save(payload)
    assert storage.load() == payload


def test_save_creates_missing_folders_and_leaves_no_temp_files(tmp_path):
    target = tmp_path / "deep" / "folder" / "data.json"
    JsonStorage(target).save({"users": [], "projects": []})
    assert target.exists()
    assert [p.name for p in target.parent.iterdir()] == ["data.json"]


def test_corrupt_json_raises_friendly_error(data_file):
    data_file.write_text("{not json")
    with pytest.raises(StorageError, match="not valid JSON"):
        JsonStorage(data_file).load()


def test_non_object_json_is_rejected(data_file):
    data_file.write_text(json.dumps([1, 2, 3]))
    with pytest.raises(StorageError):
        JsonStorage(data_file).load()


def test_environment_variable_sets_default_path(monkeypatch, tmp_path):
    target = tmp_path / "env.json"
    monkeypatch.setenv("PM_DATA_FILE", str(target))
    assert JsonStorage().path == target
