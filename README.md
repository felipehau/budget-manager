# A Personal Budget Manager

This is my first version of a small budget manager that runs in the terminal. You can add income and expenses, list them, and see a summary of where the money goes. Everything gets saved in a CSV file, so the data is still there the next time you open it.

The main idea for this release was not to build a lot of features, but to make the core reliable. So most of the work went into checking the input properly, because a budget tool that quietly accepts a negative expense or a made-up category is not really useful.

## Setup

You need [uv](https://docs.astral.sh/uv/) installed. Then, inside the project folder:

```
uv sync
```

## How to run it

All commands start with `uv run budget`. A few examples:

```
uv run budget add income 1500 --category salary
uv run budget add expense 18.5 --category food
uv run budget list
uv run budget list --kind expense --month 2026-09
uv run budget summary
uv run budget undo
```

If you are not sure what a command expects, `uv run budget --help` shows all of them.

The transactions are saved in `data/transactions.csv`, which gets created the first time you add something. To use a different file, put `--file <path>` before the command.

The program exits with `0` when everything worked and `1` when the input was invalid. Error messages go to stderr, so they don't get mixed with the normal output.

## Example with the sample data

In `data/sample_transactions.csv` I put 4 valid transactions and 8 broken ones on purpose, each one breaking a different rule (negative amount, unknown category, impossible date, duplicate id, and so on).

```
uv run budget --file data/sample_transactions.csv list
```

The program shows a warning for every broken row, with the row number so you know where to fix it, and then lists only the valid ones:

```
warning: data/sample_transactions.csv Row 5: amount must be > 0.
warning: data/sample_transactions.csv Row 6: category 'crypto' is unknown. Allowed: food, transport, housing, entertainment, health, salary, other.
...
T001  2026-09-01  income   salary           1500.00 EUR
T002  2026-09-02  expense  housing           650.00 EUR
T003  2026-09-04  expense  food               18.50 EUR
T011  2026-10-02  expense  transport          32.40 EUR
```

## Tests

```
uv run pytest
```

There are 14 tests. One is the normal case: adding an income and an expense and checking that the summary comes out right. The rest are mostly boundaries, because that's where things usually break. For example a negative amount, exactly 0, the smallest amount that should still work (0.01), an unknown category, an impossible date, and `nan` as an amount. That last one surprised me a bit, because Python accepts "nan" as a number, so I had to check for it separately.

There is also a test that saves and loads the data again to make sure nothing changes, and one that runs the whole thing through the command line.

## Project structure

```
budget-manager/
├── data/                  # sample_transactions.csv, transactions_valid.csv, transactions_invalid.csv
├── reports/               # exported monthly_summary.csv and category_ranking.csv
├── src/budget_manager/
│   ├── models.py          # what a transaction looks like
│   ├── validation.py      # input checks and error messages
│   ├── services.py        # add, filter, summary, undo
│   ├── storage.py         # reading and writing the CSV
│   ├── analysis.py        # pandas analysis (Release 2)
│   └── cli.py             # the terminal commands
└── tests/                 # test_budget.py and test_analysis.py
```

## Known limitations

This is only Release 1, so there are some things it can't do yet:

- Only EUR and USD are accepted. Other currencies are rejected, because converting between them would be a whole topic on its own.
- The categories are a fixed list in `models.py`. For a new one you have to change the code.
- If the data file has broken rows, `add` and `undo` won't save until you fix them. I did this on purpose, because otherwise saving would delete the broken rows without telling anyone.
- `undo` only removes the last transaction. You can't delete a specific one yet, which is probably the first thing I would add next.


## Release 2: pandas analysis

The second release adds analysis of a whole CSV file with pandas. The file still needs the same six columns: id, date, kind, category, amount, currency. Allowed currencies are now EUR and USD.

### Commands

Analyse a file (overview, monthly summary, expenses by category with percentages):
```
uv run budget analyze data/transactions_valid.csv
```

Filter by year-month and/or category:
```
uv run budget filter data/transactions_valid.csv --month 2026-09 --category food
```

Export the monthly summary and the category ranking as CSV files (written into `reports/`; the original file is never changed):
```
uv run budget export data/transactions_valid.csv
```

Try the file with broken rows to see the validation:
```
uv run budget analyze data/transactions_invalid.csv
```

### Example

```
Overview
currency  transactions  income  expenses  balance
     EUR            20  3770.0   1809.74  1960.26
     USD             4   300.0    180.00   120.00
```

The category percentage is each category's share of **all expenses in the same currency**. If a currency has no expenses, its percentages are shown as N/A.

### Rules for invalid rows

A row is invalid if its id is missing or repeated, its date is not a real YYYY-MM-DD date, its kind or category is not in the allowed list, its amount is missing, not a number, not finite or not above 0, or its currency is not EUR or USD. Invalid rows are listed with their line number and reason, left out of the analysis, and never deleted from the file. For a duplicated id, the first row is kept and the later ones are flagged.

### Tests

```
uv run pytest
```

24 tests: the 14 from Release 1 plus 10 for the analysis (normal summary, filter, boundaries such as an empty file or a currency without expenses, invalid data, and an export/read-back check).

### Findings from the sample data

- Housing is by far the biggest cost: 1300.00 EUR, which is 71.8% of all EUR expenses.
- EUR spending went up from 854.85 in September to 954.89 in October (+100.04), so the monthly balance dropped from 1065.15 to 895.11.
- Limitation: the data only covers two months of made-up transactions, and EUR and USD can't be compared or combined because there are no exchange rates, so these numbers say nothing about a real budget.

### Known limitations (Release 2)

- No currency conversion, so there is no single total across EUR and USD.
- Values must match exactly: "Food" or " EUR" with a space count as invalid instead of being fixed automatically.
- The analysis only reads files; it doesn't edit or delete transactions.

### Reviewed version

Commit: `d250be5`