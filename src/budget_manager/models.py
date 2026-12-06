"""Transaction schema: the record structure every other module depends on."""

from dataclasses import dataclass

# Allowed values (controlled vocabulary). Anything else is rejected.
KINDS = ("expense", "income")
CATEGORIES = ("food", "transport", "housing", "entertainment", "health", "salary", "other")
CURRENCIES = ("EUR", "USD")

# Column order used in the CSV file.
FIELDS = ["id", "date", "kind", "category", "amount", "currency"]


@dataclass
class Transaction:
    id: str          # unique identifier, e.g. "T001"
    date: str        # ISO format, e.g. "2026-09-04"
    kind: str        # "expense" or "income"
    category: str    # one of CATEGORIES, e.g. "food"
    amount: float    # always positive, e.g. 18.5
    currency: str    # ISO code, e.g. "EUR"

    def to_row(self):
        """Return the transaction as a dictionary of text, ready to write to CSV."""
        return {
            "id": self.id,
            "date": self.date,
            "kind": self.kind,
            "category": self.category,
            "amount": f"{self.amount:.2f}",
            "currency": self.currency,
        }
