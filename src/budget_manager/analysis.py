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



def filter_transactions(df, month=None, category=None):
    """
    Keep only one year-month (YYYY-MM) and/or one category. None means no filter.
    """
    if month is not None:
        df = df[df["month"] == month]
    if category is not None:
        df = df[df["category"] == category]
    return df


def totals(df, group_columns):
    """
    Income, expenses and balance for each group. Currencies are never mixed,
    because 'currency' is always one of the group columns.
    """
    income = df[df["kind"] == "income"].groupby(group_columns)["amount"].sum()
    expenses = df[df["kind"] == "expense"].groupby(group_columns)["amount"].sum()

    result = pd.DataFrame({"income": income, "expenses": expenses}).fillna(0)
    result["balance"] = result["income"] - result["expenses"]
    return result.round(2).reset_index()


def overview(df):
    """
    Number of transactions, total income, total expenses and balance per currency.
    """
    result = totals(df, ["currency"])
    counts = df.groupby("currency")["id"].count().reset_index(name="transactions")
    return counts.merge(result, on="currency")


def monthly_summary(df):
    """
    Income, expenses and balance for each currency and year-month.
    """
    return totals(df, ["currency", "month"])


def category_ranking(df):
    """
    Total spending per category, highest first, with each category's share of
    the total expenses in the same currency (denominator = all expenses in that currency).
    """
    expenses = df[df["kind"] == "expense"]
    ranking = expenses.groupby(["currency", "category"])["amount"].sum().reset_index(name="total_expenses")

    currency_total = ranking.groupby("currency")["total_expenses"].transform("sum")
    ranking["percent_of_expenses"] = (ranking["total_expenses"] / currency_total * 100).round(1)

    ranking = ranking.sort_values(["currency", "total_expenses"], ascending=[True, False])
    ranking["total_expenses"] = ranking["total_expenses"].round(2)
    return ranking.reset_index(drop=True)


def currencies_without_expenses(df):
    """
    Currencies in the data that have no expenses: their percentages are N/A.
    """
    with_expenses = set(df[df["kind"] == "expense"]["currency"])
    result = []
    for currency in sorted(set(df["currency"])):
        if currency not in with_expenses:
            result.append(currency)
    return result



def export_reports(df, output_folder, source_path):
    """
    Write monthly_summary.csv and category_ranking.csv to output_folder.
    Returns the two paths. Refuses to overwrite the original transaction file.
    """
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)
    monthly_path = output_folder / "monthly_summary.csv"
    ranking_path = output_folder / "category_ranking.csv"

    for path in (monthly_path, ranking_path):
        if path.resolve() == Path(source_path).resolve():
            raise ValueError(f"refusing to overwrite the original file '{source_path}'.")

    monthly_summary(df).to_csv(monthly_path, index=False)
    category_ranking(df).to_csv(ranking_path, index=False)
    return monthly_path, ranking_path