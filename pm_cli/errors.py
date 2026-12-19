"""Custom exceptions. Every expected, user-facing problem is a TrackerError,
so the CLI can show a friendly message instead of a traceback."""


class TrackerError(Exception):
    """Base class for all expected errors."""


class ValidationError(TrackerError):
    """The user supplied invalid input."""


class NotFoundError(TrackerError):
    """A user, project, or task does not exist."""


class DuplicateError(TrackerError):
    """The item already exists."""


class StorageError(TrackerError):
    """The data file could not be read or written."""
