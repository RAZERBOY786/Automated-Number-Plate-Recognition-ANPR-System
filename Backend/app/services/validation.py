"""Validation of Indian vehicle registration numbers.

This performs *format* validation only. It does NOT confirm that a registration
actually exists in government/Vahan records.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

# State / Union Territory registration prefixes (including historical codes).
STATE_CODES: frozenset[str] = frozenset(
    {
        "AN",  # Andaman & Nicobar
        "AP",  # Andhra Pradesh
        "AR",  # Arunachal Pradesh
        "AS",  # Assam
        "BR",  # Bihar
        "CG",  # Chhattisgarh
        "CH",  # Chandigarh
        "DD",  # Daman & Diu (historical)
        "DL",  # Delhi
        "DN",  # Dadra & Nagar Haveli (historical)
        "GA",  # Goa
        "GJ",  # Gujarat
        "HP",  # Himachal Pradesh
        "HR",  # Haryana
        "JH",  # Jharkhand
        "JK",  # Jammu & Kashmir
        "KA",  # Karnataka
        "KL",  # Kerala
        "LA",  # Ladakh
        "LD",  # Lakshadweep
        "MH",  # Maharashtra
        "ML",  # Meghalaya
        "MN",  # Manipur
        "MP",  # Madhya Pradesh
        "MZ",  # Mizoram
        "NL",  # Nagaland
        "OD",  # Odisha
        "OR",  # Odisha (old)
        "PB",  # Punjab
        "PY",  # Puducherry
        "RJ",  # Rajasthan
        "SK",  # Sikkim
        "TN",  # Tamil Nadu
        "TR",  # Tripura
        "TS",  # Telangana
        "UK",  # Uttarakhand
        "UP",  # Uttar Pradesh
        "WB",  # West Bengal
    }
)

# Standard format, e.g. WB06AB1234, DL8CAF5030, MH12DE1433
STANDARD_PATTERN = re.compile(r"^([A-Z]{2})([0-9]{1,2})([A-Z]{1,3})([0-9]{4})$")

# Bharat (BH) series, e.g. 22BH1234AB
BH_PATTERN = re.compile(r"^([0-9]{2})BH([0-9]{4})([A-Z]{1,2})$")

# Diplomatic / consular, e.g. 22CD1234
DIPLOMATIC_PATTERN = re.compile(r"^([0-9]{2})(CD|CC)([0-9]{1,4})([A-Z]{0,2})$")


@dataclass
class ValidationResult:
    normalized_number: str
    is_valid: bool
    status: str  # "valid" | "invalid" | "uncertain"
    validation_message: str
    matched_format: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "normalized_number": self.normalized_number,
            "is_valid": self.is_valid,
            "status": self.status,
            "validation_message": self.validation_message,
            "matched_format": self.matched_format,
        }


def normalize_registration(value: str) -> str:
    """Uppercase and remove everything except letters and digits."""
    if not value:
        return ""
    return re.sub(r"[^A-Za-z0-9]", "", value).upper()


def validate_registration(
    value: str, ocr_confidence: Optional[float] = None
) -> ValidationResult:
    """Validate an Indian registration number string."""
    normalized = normalize_registration(value)

    if not normalized:
        return ValidationResult(
            normalized_number="",
            is_valid=False,
            status="invalid",
            validation_message="No text to validate",
        )

    # --- Standard state series -------------------------------------------
    match = STANDARD_PATTERN.match(normalized)
    if match:
        state_code, _rto, _series, _number = match.groups()
        if state_code in STATE_CODES:
            return ValidationResult(
                normalized_number=normalized,
                is_valid=True,
                status="valid",
                validation_message="Valid registration format",
                matched_format="standard",
            )
        return ValidationResult(
            normalized_number=normalized,
            is_valid=False,
            status="invalid",
            validation_message=f"Unknown state/UT code '{state_code}'",
            matched_format="standard",
        )

    # --- Bharat (BH) series ----------------------------------------------
    if BH_PATTERN.match(normalized):
        return ValidationResult(
            normalized_number=normalized,
            is_valid=True,
            status="valid",
            validation_message="Valid Bharat (BH) series format",
            matched_format="bharat",
        )

    # --- Diplomatic / consular -------------------------------------------
    if DIPLOMATIC_PATTERN.match(normalized):
        return ValidationResult(
            normalized_number=normalized,
            is_valid=True,
            status="valid",
            validation_message="Valid diplomatic registration format",
            matched_format="diplomatic",
        )

    # --- Not matched ------------------------------------------------------
    # Decide whether it looks like OCR noise (uncertain) or simply invalid.
    plausible_length = 7 <= len(normalized) <= 11
    has_digit = any(ch.isdigit() for ch in normalized)
    has_alpha = any(ch.isalpha() for ch in normalized)
    low_confidence = ocr_confidence is not None and ocr_confidence < 0.55

    if plausible_length and has_digit and has_alpha and low_confidence:
        return ValidationResult(
            normalized_number=normalized,
            is_valid=False,
            status="uncertain",
            validation_message=(
                "Format not recognised and OCR confidence is low. "
                "Manual verification recommended."
            ),
        )

    if plausible_length and has_digit and has_alpha:
        return ValidationResult(
            normalized_number=normalized,
            is_valid=False,
            status="uncertain",
            validation_message=(
                "Text resembles a registration but does not match a known format."
            ),
        )

    return ValidationResult(
        normalized_number=normalized,
        is_valid=False,
        status="invalid",
        validation_message="Not a valid Indian registration number format",
    )
