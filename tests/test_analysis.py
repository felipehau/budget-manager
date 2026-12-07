"""
Tests for the pandas analysis (Second Release).

Run with:  uv run pytest
"""

from pathlib import Path

import pandas as pd
import pytest

from budget_manager import analysis
from budget_manager.cli import main

DATA = Path(__file__).parent.parent / "data"

def valid_rows(path):
    """
    Load a CSV and return only the valid rows within.
    """
    valid, invalid = analysis.validate(analysis.load_csv(path))
    return valid


# 1. Summary Normal 

def test_overview_of_valid_sample():
    result = analysis.overview(valid_rows(DATA / "transactions_valid.csv"))
    eur = result[result["currency"] == "EUR"].iloc[0]          #I lock here is like "take first row"
    usd = result[result["currency"] == "USD"].iloc[0]

    assert eur["transactions"] == 20
    assert eur["income"] == 3770.0
    assert eur["expenses"] == 1809.74
    assert eur["balance"] == 1960.26
    assert usd["income"] == 300.0
    assert usd["expenses"] == 180.0


def test_monthly_summary_september_eur():
    monthly = analysis.monthly_summary(valid_rows(DATA / "transactions_valid.csv"))
    september = monthly[(monthly["currency"] == "EUR") & (monthly["month"] == "2026-09")].iloc[0]

    assert september["income"] == 1920.0
    assert september["expenses"] == 854.85
    assert september["balance"] == 1065.15


def test_category_ranking_is_sorted_and_percentages_add_up():
    ranking = analysis.category_ranking(valid_rows(DATA / "transactions_valid.csv"))
    eur = ranking[ranking["currency"] == "EUR"]

    assert list(eur["category"])[:2] == ["housing", "food"]
    assert eur.iloc[0]["percent_of_expenses"] == 71.8
    assert round(eur["percent_of_expenses"].sum()) == 100


# 2. Filter implementation

def test_filter_by_month_and_category():
    selected = analysis.filter_transactions(valid_rows(DATA / "transactions_valid.csv"),
                                            month="2026-09", category="food")

    assert list(selected["id"]) == ["T003", "T005", "T009"]
    assert round(selected["amount"].sum(), 2) == 117.55


# 3. Boundary cases

def test_currency_with_only_income_has_no_percentages(tmp_path):
    path = tmp_path / "only_income.csv"
    path.write_text("id,date,kind,category,amount,currency\n"
                    "T1,2026-09-01,income,salary,100.00,EUR\n")
    valid = valid_rows(path)

    assert analysis.category_ranking(valid).empty
    assert analysis.currencies_without_expenses(valid) == ["EUR"]


def test_empty_file_and_header_only_file_give_clear_errors(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("")
    header_only = tmp_path / "header_only.csv"
    header_only.write_text("id,date,kind,category,amount,currency\n")

    with pytest.raises(ValueError, match="is empty"):
        analysis.load_csv(empty)
    with pytest.raises(ValueError, match="has no transactions"):
        analysis.load_csv(header_only)


def test_missing_file_and_missing_column(tmp_path):
    no_currency = tmp_path / "no_currency.csv"
    no_currency.write_text("id,date,kind,category,amount\nT1,2026-09-01,income,salary,10\n")

    with pytest.raises(FileNotFoundError):
        analysis.load_csv(tmp_path / "does_not_exist.csv")
    with pytest.raises(ValueError, match="missing column"):
        analysis.load_csv(no_currency)


# 4. Invalid data

def test_invalid_sample_rows_are_reported_with_reasons():
    original = analysis.load_csv(DATA / "transactions_invalid.csv")
    valid, invalid = analysis.validate(original)

    assert list(valid["id"]) == ["T101", "T102"]
    assert len(invalid) == 10
    assert len(valid) + len(invalid) == len(original)  # no row disappears

    reasons = list(invalid["reason"])
    assert reasons[0] == "duplicate id (the first row with this id is kept)"
    assert reasons[1] == "date is missing or not a real YYYY-MM-DD date"
    assert reasons[2] == "amount must be > 0"
    assert reasons[3] == "amount is not a number"


# 5. Lastly, export and read back

def test_export_and_read_back(tmp_path):
    valid = valid_rows(DATA / "transactions_valid.csv")
    monthly_path, ranking_path = analysis.export_reports(valid, tmp_path, DATA / "transactions_valid.csv")

    monthly = pd.read_csv(monthly_path)
    assert list(monthly.columns) == ["currency", "month", "income", "expenses", "balance"]
    assert len(monthly) == 4
    october_usd = monthly[(monthly["currency"] == "USD") & (monthly["month"] == "2026-10")].iloc[0]
    assert october_usd["balance"] == -120.0

    ranking = pd.read_csv(ranking_path)
    assert list(ranking.columns) == ["currency", "category", "total_expenses", "percent_of_expenses"]


def test_export_does_not_change_the_original_file(tmp_path):
    original = DATA / "transactions_valid.csv"
    before = original.read_text()
    assert main(["export", str(original), "--out", str(tmp_path)]) == 0
    assert original.read_text() == before

    