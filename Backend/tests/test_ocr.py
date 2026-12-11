"""OCR parsing tests using a fake EasyOCR reader."""

from __future__ import annotations

import numpy as np
import pytest

from app.services import ocr
from app.services.ocr import parse_easyocr_output, recognize_text


class _FakeReader:
    def __init__(self, results):
        self._results = results
        self.calls = 0

    def readtext(self, image, **kwargs):
        self.calls += 1
        return self._results


def test_parse_easyocr_output_builds_clean_text():
    raw = [
        ([[0, 0], [10, 0], [10, 10], [0, 10]], "WB 06", 0.95),
        ([[20, 0], [40, 0], [40, 10], [20, 10]], "AB 1234", 0.93),
    ]
    result = parse_easyocr_output(raw)
    assert result.registration_number == "WB06AB1234"
    assert result.raw_text == "WB 06 AB 1234"
    assert 0.9 <= result.confidence <= 0.96
    assert result.is_low_confidence is False


def test_parse_easyocr_output_empty():
    result = parse_easyocr_output([])
    assert result.registration_number == ""
    assert result.is_low_confidence is True
    assert result.message is not None


def test_recognize_text_uses_reader():
    reader = _FakeReader([([[0, 0], [5, 0], [5, 5], [0, 5]], "MH12DE1433", 0.88)])
    ocr.set_reader(reader)

    image = np.zeros((30, 120, 3), dtype=np.uint8)
    result = recognize_text(image)

    assert reader.calls == 1
    assert result.registration_number == "MH12DE1433"
    assert result.confidence == pytest.approx(0.88)

    ocr.set_reader(None)


def test_recognize_text_empty_image_does_not_call_reader():
    reader = _FakeReader([])
    ocr.set_reader(reader)

    result = recognize_text(np.zeros((0, 0, 3), dtype=np.uint8))

    assert reader.calls == 0
    assert result.registration_number == ""
    ocr.set_reader(None)
