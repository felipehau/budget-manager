"""Persistence: load and save transactions as a CSV file."""

import csv
from pathlib import Path

from budget_manager.models import FIELDS
from budget_manager.validation import validate_transaction


def load_transactions(path):
    """Read transactions from a CSV file.

    Returns two lists: (valid transactions, error messages).
    Invalid rows are never silently fixed - each one becomes an error message
    like "Row 4: amount must be > 0." (row 1 is the header).
    A file that does not exist yet simply means "no transactions".
    """
    path = Path(path)
    if not path.exists():
        return [], []

    transactions = []
    errors = []
    seen_ids = set()
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row_number, row in enumerate(reader, start=2):
            try:
                tx = validate_transaction(row)
            except ValueError as error:
                errors.append(f"Row {row_number}: {error}")
                continue
            if tx.id in seen_ids:
                errors.append(f"Row {row_number}: id '{tx.id}' is a duplicate.")
                continue
            seen_ids.add(tx.id)
            transactions.append(tx)
    return transactions, errors


def save_transactions(path, transactions):
    """Write all transactions to the CSV file, replacing its old contents."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for tx in transactions:
            writer.writerow(tx.to_row())
