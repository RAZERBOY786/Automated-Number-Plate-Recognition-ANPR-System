"""Indian registration validation tests."""

from __future__ import annotations

import pytest

from app.services.validation import normalize_registration, validate_registration


@pytest.mark.parametrize(
    "value",
    ["WB06AB1234", "DL8CAF5030", "MH12DE1433", "KA01AB1234", "TN10AZ0001"],
)
def test_valid_standard_numbers(value):
    result = validate_registration(value)
    assert result.is_valid is True
    assert result.status == "valid"
    assert result.normalized_number == value


def test_bharat_series_valid():
    result = validate_registration("22BH1234AB")
    assert result.is_valid is True
    assert result.matched_format == "bharat"


def test_lowercase_and_spaces_are_normalised():
    result = validate_registration("wb 06 ab 1234")
    assert result.normalized_number == "WB06AB1234"
    assert result.is_valid is True


def test_unknown_state_code_is_invalid():
    result = validate_registration("ZZ06AB1234")
    assert result.is_valid is False
    assert result.status == "invalid"
    assert "state" in result.validation_message.lower()


def test_garbage_text_is_invalid():
    result = validate_registration("Hello World")
    assert result.is_valid is False
    assert result.status == "invalid"


def test_plausible_but_malformed_is_uncertain():
    # Looks like a plate but does not match any known structure.
    result = validate_registration("WB06123AB", ocr_confidence=0.9)
    assert result.is_valid is False
    assert result.status == "uncertain"


def test_empty_value_is_invalid():
    result = validate_registration("   ")
    assert result.is_valid is False
    assert result.status == "invalid"


def test_normalize_registration_strips_symbols():
    assert normalize_registration("wb-06/ab 1234!") == "WB06AB1234"
