from datetime import date

import pytest

from pm_cli.errors import ValidationError
from pm_cli.utils import clean_email, clean_text, format_date, key, parse_date


def test_key_ignores_case_and_extra_spaces():
    assert key("  CLI   Tool ") == key("cli tool")


def test_clean_text_trims_and_collapses_spaces():
    assert clean_text("  Alex   Doe ", "Name") == "Alex Doe"


@pytest.mark.parametrize("bad", ["", "   ", None, 5])
def test_clean_text_rejects_empty_or_non_text(bad):
    with pytest.raises(ValidationError):
        clean_text(bad, "Name")


def test_clean_text_rejects_too_long():
    with pytest.raises(ValidationError):
        clean_text("x" * 81, "Name")


def test_clean_email_accepts_valid_and_blank():
    assert clean_email(" a@b.co ") == "a@b.co"
    assert clean_email("") is None
    assert clean_email(None) is None


def test_clean_email_rejects_invalid():
    with pytest.raises(ValidationError):
        clean_email("not-an-email")


def test_parse_date_understands_common_formats():
    assert parse_date("2026-12-31") == date(2026, 12, 31)
    assert parse_date("31 Dec 2026") == date(2026, 12, 31)
    assert parse_date(None) is None


def test_parse_date_rejects_nonsense():
    with pytest.raises(ValidationError):
        parse_date("not a date")


def test_format_date():
    assert format_date(date(2026, 12, 31)) == "31 Dec 2026"
    assert format_date(None) == "-"
