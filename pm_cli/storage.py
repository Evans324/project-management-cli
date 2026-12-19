"""JSON file persistence with safe saving and clear error messages."""

import json
import logging
import os
import tempfile
from pathlib import Path

from .errors import StorageError

log = logging.getLogger(__name__)

DEFAULT_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "data.json"


class JsonStorage:
    """Loads and saves the whole data set as one JSON document."""

    def __init__(self, path=None):
        chosen = path or os.environ.get("PM_DATA_FILE") or DEFAULT_DATA_FILE
        self.path = Path(chosen)

    def load(self):
        if not self.path.exists():
            log.debug("No data file at %s yet; starting empty.", self.path)
            return {"users": [], "projects": []}

        try:
            text = self.path.read_text(encoding="utf-8")
        except OSError as exc:
            raise StorageError(f"Could not read {self.path}: {exc}") from exc

        if not text.strip():
            return {"users": [], "projects": []}

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"{self.path} is not valid JSON ({exc}). "
                "Fix the file or delete it to start fresh."
            ) from exc

        if not isinstance(data, dict):
            raise StorageError(f"{self.path} must contain a JSON object.")

        log.debug("Loaded data from %s", self.path)
        return data

    def save(self, data):
        """Write to a temporary file first, then swap it in.

        This way a crash while saving can never leave a half-written data file.
        """
        tmp_path = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w", dir=self.path.parent, suffix=".tmp", delete=False, encoding="utf-8"
            ) as tmp:
                tmp_path = tmp.name
                json.dump(data, tmp, indent=2)
                tmp.write("\n")
            os.replace(tmp_path, self.path)
            log.debug("Saved data to %s", self.path)
        except OSError as exc:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise StorageError(f"Could not save to {self.path}: {exc}") from exc
