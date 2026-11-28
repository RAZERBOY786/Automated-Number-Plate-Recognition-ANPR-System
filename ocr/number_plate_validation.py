from .text_processing import normalize_text, contextual_format_correction, PLATE_PATTERNS


def validate_indian_plate(text: str):
    raw = normalize_text(text)
    corrected = contextual_format_correction(raw)
    for pat in PLATE_PATTERNS:
        if pat.match(corrected):
            return {
                "input": text,
                "normalized": raw,
                "plate": corrected,
                "valid": True,
                "format": pat.pattern,
                "message": "Valid Indian registration format (pattern match).",
            }
    # If it has reasonable length but unknown format, report as invalid/unknown format.
    if 8 <= len(corrected) <= 13:
        return {
            "input": text,
            "normalized": raw,
            "plate": corrected,
            "valid": False,
            "format": None,
            "message": "Does not match supported Indian registration patterns; manual review recommended.",
        }
    return {
        "input": text,
        "normalized": raw,
        "plate": corrected,
        "valid": False,
        "format": None,
        "message": "Invalid or incomplete registration number.",
    }
