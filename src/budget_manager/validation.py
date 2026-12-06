"""Boundary checks: turn raw input into a valid Transaction or a clear error message."""

import math
from datetime import date

from budget_manager.models import CATEGORIES, CURRENCIES, KINDS, Transaction


def get_field(row, name):
    """Return a field as clean text. Missing or empty fields become ""."""
    value = row.get(name)
    if value is None:
        return ""
    return str(value).strip()


def validate_transaction(row):
    """Check one raw record (a dictionary of text values).

    Returns a Transaction if everything is valid.
    Raises ValueError with an actionable message if anything is wrong.
    """
    tx_id = get_field(row, "id")
    if tx_id == "":
        raise ValueError("id is missing.")

    date_text = get_field(row, "date")
    try:
        date.fromisoformat(date_text)
    except ValueError:
        raise ValueError(f"date '{date_text}' is not a valid date (use YYYY-MM-DD).")

    kind = get_field(row, "kind").lower()
    if kind not in KINDS:
        raise ValueError(f"kind '{kind}' must be one of: {', '.join(KINDS)}.")

    category = get_field(row, "category").lower()
    if category not in CATEGORIES:
        raise ValueError(f"category '{category}' is unknown. Allowed: {', '.join(CATEGORIES)}.")

    amount_text = get_field(row, "amount")
    try:
        amount = float(amount_text)
    except ValueError:
        raise ValueError(f"amount '{amount_text}' is not a number.")
    if not math.isfinite(amount):
        raise ValueError(f"amount '{amount_text}' must be a real number.")
    if amount <= 0:
        raise ValueError("amount must be > 0.")

    currency = get_field(row, "currency").upper()
    if currency not in CURRENCIES:
        raise ValueError(f"currency '{currency}' is not supported. Allowed: {', '.join(CURRENCIES)}.")

    return Transaction(tx_id, date_text, kind, category, round(amount, 2), currency)
