""" 
The pandas analysis of the transactions. 
"""

from pathlib import Path
import pandas as pd
from budget_manager.models import CATEGORIES, CURRENCIES, KINDS

REQUIRED_COLUMNS = ["id", "date", "kind", "category", "amount", "currency"]

def load_csv(path):
    """
    Load a transactions CSV into a DataFrame, or raising clear error.
    """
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



def add_reason(df, problem, message):
    """
    Write the message into 'reason' for every row with this problem
    that does not have a reason yet (so each row keeps its first problem).
    """
    no_reason_yet = df["reason"] == ""
    df.loc[problem & no_reason_yet, "reason"] = message


def validate(df):
    """
    Split rows into (valid, invalid). Invalid rows then have a 'reason' column.
    Nothing is corrected or deleted: every row ends up in exactly one of the two tables.
    """
    df = df.copy()
    df["row"] = df.index + 2  # line number in the CSV file (line 1 is the header)
    df["reason"] = ""

    dates = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    amounts = pd.to_numeric(df["amount"], errors="coerce")

    add_reason(df, df["id"].isna(), "id is missing")
    add_reason(df, dates.isna(), "date is missing or not a real YYYY-MM-DD date")
    add_reason(df, ~df["kind"].isin(KINDS), "kind must be expense or income")
    add_reason(df, ~df["category"].isin(CATEGORIES), "category is not in the allowed list")
    add_reason(df, df["amount"].isna(), "amount is missing")
    add_reason(df, amounts.isna(), "amount is not a number")
    add_reason(df, amounts.abs() == float("inf"), "amount must be a finite number")
    add_reason(df, amounts <= 0, "amount must be > 0")
    add_reason(df, ~df["currency"].isin(CURRENCIES), "currency is not supported")
    add_reason(df, df["id"].duplicated(keep="first") & df["id"].notna(),
               "duplicate id (the first row with this id is kept)")


    invalid = df[df["reason"] != ""]
    valid = df[df["reason"] == ""].copy()

    valid["date"] = pd.to_datetime(valid["date"], format="%Y-%m-%d")
    valid["amount"] = pd.to_numeric(valid["amount"])
    valid["month"] = valid["date"].dt.strftime("%Y-%m")
    valid = valid.drop(columns=["row", "reason"])

    invalid = invalid[["row", "id", "reason"]].fillna({"id": "(missing)"})
    return valid, invalid