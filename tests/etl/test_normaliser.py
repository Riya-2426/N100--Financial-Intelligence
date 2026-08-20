
import pandas as pd
import pytest

from src.etl.normaliser import normalize_year


def test_four_digit_year():
    assert normalize_year("2024") == 2024


def test_four_digit_year_with_spaces():
    assert normalize_year(" 2024 ") == 2024


def test_year_as_integer():
    assert normalize_year(2024) == 2024


def test_year_as_float():
    assert normalize_year(2024.0) == 2024


def test_year_with_month_prefix():
    assert normalize_year("Mar-2024") == 2024


def test_year_with_month_suffix():
    assert normalize_year("2024-Mar") == 2024


def test_year_with_date_format():
    assert normalize_year("31-Mar-2024") == 2024


def test_year_embedded_in_text():
    assert normalize_year("FY2023") == 2023


def test_year_embedded_in_text_with_spaces():
    assert normalize_year("FY 2022 Results") == 2022


def test_two_digit_year_24():
    assert normalize_year("Mar-24") == 2024


def test_two_digit_year_49():
    assert normalize_year("Mar-49") == 2049


def test_two_digit_year_50():
    assert normalize_year("Mar-50") == 1950


def test_two_digit_year_99():
    assert normalize_year("Mar-99") == 1999


def test_two_digit_year_00():
    assert normalize_year("Mar-00") == 2000


def test_none_value():
    assert normalize_year(None) is None


def test_nan_value():
    assert normalize_year(float("nan")) is None


def test_pandas_nan():
    assert normalize_year(pd.NA) is None


def test_invalid_text():
    with pytest.raises(ValueError):
        normalize_year("InvalidYear")


def test_empty_string():
    with pytest.raises(ValueError):
        normalize_year("")


def test_invalid_numeric_string():
    with pytest.raises(ValueError):
        normalize_year("123")
