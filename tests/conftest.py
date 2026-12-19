import pytest

from pm_cli.storage import JsonStorage
from pm_cli.tracker import ProjectTracker


@pytest.fixture
def data_file(tmp_path):
    """A throwaway data file, so tests never touch the real data."""
    return tmp_path / "data.json"


@pytest.fixture
def tracker(data_file):
    return ProjectTracker(JsonStorage(data_file))
