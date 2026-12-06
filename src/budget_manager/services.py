"""Budget logic: add, filter, summarize and undo. No printing, no file access."""

from datetime import date

from budget_manager.validation import validate_transaction


def next_id(transactions):
    """Return the next free id, e.g. "T004" if the highest id so far is "T003"."""
    highest = 0
    for tx in transactions:
        if tx.id.startswith("T") and tx.id[1:].isdigit():
            highest = max(highest, int(tx.id[1:]))
    return f"T{highest + 1:03d}"


def add_transaction(transactions, kind, category, amount, date_text=None, currency="EUR"):
    """Validate a new transaction, add it to the list and return it.

    Raises ValueError (from validation) if any value is invalid.
    """
    if date_text is None:
        date_text = date.today().isoformat()
    row = {
        "id": next_id(transactions),
        "date": date_text,
        "kind": kind,
        "category": category,
        "amount": amount,
        "currency": currency,
    }
    tx = validate_transaction(row)
    transactions.append(tx)
    return tx


def filter_transactions(transactions, kind=None, category=None, month=None):
    """Return only the transactions that match every filter given.

    month uses the format YYYY-MM, e.g. "2026-09".
    """
    result = []
    for tx in transactions:
        if kind is not None and tx.kind != kind:
            continue
        if category is not None and tx.category != category:
            continue
        if month is not None and not tx.date.startswith(month):
            continue
        result.append(tx)
    return result


def summarize(transactions):
    """Return total income, total expenses, balance and expenses per category."""
    income = 0.0
    expenses = 0.0
    by_category = {}
    for tx in transactions:
        if tx.kind == "income":
            income += tx.amount
        else:
            expenses += tx.amount
            by_category[tx.category] = by_category.get(tx.category, 0.0) + tx.amount
    return {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "balance": round(income - expenses, 2),
        "by_category": by_category,
    }


def undo_last(transactions):
    """Remove and return the most recently added transaction."""
    if len(transactions) == 0:
        raise ValueError("there is nothing to undo.")
    return transactions.pop()
