"""Small reusable helpers: validation, dates, and name matching."""

import re
from datetime import date, datetime

from dateutil import parser as date_parser

from .errors import ValidationError

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def key(text):
    """Case-insensitive lookup key, so 'alex' and 'Alex ' match."""
    return " ".join(str(text).split()).casefold()


def clean_text(value, field, max_length=80):
    """Trim and validate a required text value."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} cannot be empty.")
    cleaned = " ".join(value.split())
    if len(cleaned) > max_length:
        raise ValidationError(f"{field} must be {max_length} characters or fewer.")
    return cleaned


def clean_email(value):
    """Return a valid email, or None when no email was given."""
    if value is None or not str(value).strip():
        return None
    email = str(value).strip()
    if not EMAIL_PATTERN.match(email):
        raise ValidationError(f"'{email}' is not a valid email address.")
    return email


def parse_date(value):
    """Turn text such as '2026-12-31' or '31 Dec 2026' into a date."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date_parser.parse(str(value)).date()
    except (ValueError, OverflowError) as exc:
        raise ValidationError(
            f"Could not understand the date '{value}'. Try 2026-12-31."
        ) from exc


def format_date(value):
    """Friendly date for display, or '-' when there is none."""
    return value.strftime("%d %b %Y") if value else "-"


def timestamp():
    """Current time as an ISO string, used for created_at fields."""
    return datetime.now().isoformat(timespec="seconds")
