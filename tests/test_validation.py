from ocr.number_plate_validation import validate_indian_plate


def test_valid_standard_plate():
    res = validate_indian_plate("MH12DE1433")
    assert res["valid"] is True
    assert res["plate"] == "MH12DE1433"


def test_valid_with_spaces():
    res = validate_indian_plate("WB 01 AB 1234")
    assert res["valid"] is True
    assert res["plate"] == "WB01AB1234"


def test_invalid_plate():
    res = validate_indian_plate("ABC")
    assert res["valid"] is False
