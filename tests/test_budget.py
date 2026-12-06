"""Tests: one normal case, boundary cases, malformed input and a persistence round-trip.

Run with:  uv run pytest
"""

from pathlib import Path

import pytest

from budget_manager import services, storage
from budget_manager.cli import main

SAMPLE_FILE = Path(__file__).parent.parent / "data" / "sample_transactions.csv"


# Normal case 

def test_add_and_summarize_normal_case():
    transactions = []
    services.add_transaction(transactions, "income", "salary", "1500", "2026-09-01")
    tx = services.add_transaction(transactions, "expense", "food", "18.5", "2026-09-04")

    assert tx.id == "T002"
    assert tx.amount == 18.5
    assert services.summarize(transactions) == {
        "income": 1500.0,
        "expenses": 18.5,
        "balance": 1481.5,
        "by_category": {"food": 18.5},
    }


#  Boundary cases 

def test_negative_amount_is_rejected():
    transactions = []
    with pytest.raises(ValueError, match="amount must be > 0"):
        services.add_transaction(transactions, "expense", "food", "-5", "2026-09-04")
    assert transactions == []  # nothing was added


def test_zero_amount_is_rejected():
    with pytest.raises(ValueError, match="amount must be > 0"):
        services.add_transaction([], "expense", "food", "0", "2026-09-04")


def test_smallest_positive_amount_is_accepted():
    tx = services.add_transaction([], "expense", "food", "0.01", "2026-09-04")
    assert tx.amount == 0.01


def test_unknown_category_is_rejected_not_silently_accepted():
    with pytest.raises(ValueError, match="category 'crypto' is unknown"):
        services.add_transaction([], "expense", "crypto", "10", "2026-09-04")


def test_impossible_date_is_rejected():
    with pytest.raises(ValueError, match="not a valid date"):
        services.add_transaction([], "expense", "food", "10", "2026-09-31")


def test_nan_amount_is_rejected():
    with pytest.raises(ValueError, match="real number"):
        services.add_transaction([], "expense", "food", "nan", "2026-09-04")


def test_undo_on_empty_list_is_rejected():
    with pytest.raises(ValueError, match="nothing to undo"):
        services.undo_last([])


# Malformed input file 

def test_sample_file_keeps_valid_rows_and_reports_invalid_ones():
    transactions, errors = storage.load_transactions(SAMPLE_FILE)

    assert [tx.id for tx in transactions] == ["T001", "T002", "T003", "T011"]
    assert len(errors) == 8
    assert "Row 5: amount must be > 0." in errors
    assert "Row 11: id 'T003' is a duplicate." in errors


# Persistence round-trip 

def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "transactions.csv"
    transactions = []
    services.add_transaction(transactions, "income", "salary", "1500", "2026-09-01")
    services.add_transaction(transactions, "expense", "food", "18.5", "2026-09-04")

    storage.save_transactions(path, transactions)
    loaded, errors = storage.load_transactions(path)

    assert errors == []
    assert loaded == transactions


def test_missing_file_means_no_transactions(tmp_path):
    assert storage.load_transactions(tmp_path / "does_not_exist.csv") == ([], [])


# End-to-end through the CLI 

def test_cli_add_list_undo_end_to_end(tmp_path, capsys):
    path = str(tmp_path / "transactions.csv")

    assert main(["--file", path, "add", "expense", "18.5", "--category", "food", "--date", "2026-09-04"]) == 0
    assert main(["--file", path, "list"]) == 0
    assert "T001  2026-09-04  expense" in capsys.readouterr().out

    # undo must also change the file, not only the list in memory
    assert main(["--file", path, "undo"]) == 0
    loaded, errors = storage.load_transactions(path)
    assert loaded == []


def test_cli_invalid_amount_returns_exit_code_1(tmp_path, capsys):
    path = str(tmp_path / "transactions.csv")

    assert main(["--file", path, "add", "expense", "-5", "--category", "food"]) == 1
    captured = capsys.readouterr()
    assert "error: amount must be > 0." in captured.err
    assert captured.out == ""


def test_summary_for_one_month_only():
    transactions = []
    services.add_transaction(transactions, "expense", "food", "10", "2026-09-04")
    services.add_transaction(transactions, "expense", "food", "20", "2026-10-04")

    september = services.filter_transactions(transactions, month="2026-09")

    assert services.summarize(september)["expenses"] == 10.0