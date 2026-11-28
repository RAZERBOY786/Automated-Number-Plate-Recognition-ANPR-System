from ocr.text_processing import normalize_text, contextual_format_correction


def test_normalize_text():
    assert normalize_text(" mh 12 de 1433 ") == "MH12DE1433"


def test_contextual_correction_standard():
    # Common OCR confusion in digit/alpha positions should be corrected contextually
    assert contextual_format_correction("MH12DE1433") == "MH12DE1433"
