""" The Pandas Analysis of the transactions. """

from pathlib import Path
import pandas as pd
from budget_manager.models import CATEGORIES, CURRENCIES, KINDS

REQUIRED_COLUMNS = ["id", "date", "kind", "category", "amount", "currency"]

def load_csv(path):
    """ Load a transactions CSV into a DataFrame, or raising clear error. """
    if not Path(path).exists():
        raise FileNotFoundError(f"file '{path}' does not exist.")


    try:
        df = pd.read_csv(path, dtype=str)
    except pd.errors.EmptyDataError:
        raise ValueError(f"file '{path}' is empty.")

    missing = []
    for column in REQUIRED_COLUMNS:
        if column not in df.columns:
            missing.append(column)
    if missing:
        raise ValueError(f"file '{path}' is missing column(s): {', '.join(missing)}.")

    if df.empty:
        raise ValueError(f"file '{path}' has no transactions.")


    return df