# AI Disclosure

Tool used: Claude (Anthropic), used it as a step by step tutor

What it generated or modified: For Release 2, Claude provided reference code for `src/budget_manager/analysis.py`, the analyze, filter and export commands in `cli.py`, and `tests/test_analysis.py`, plus the two sample CSV files and drafts of the Release 2 sections of `README.md` and `DESIGN.md`. Release 1 was also built with Claude’s help.

How I worked: I used Claude as a tutor to learn pandas. For each part I read the explanation, tried to write the code myself first, then compared it with the reference. I added everything to the project step by step, ran the commands and tests after each step, and checked the numbers against my own calculations from the CSV.

What I wrote or changed myself: I wrote the filter and invalid-row tests myself after seeing how the others were structured. I also changed the export path handling so it creates the `reports/` folder if it doesn’t exist, and I cleaned up a few variable names and comments while going through the code. Lastly, I worked on the documentation sections that needed to be updated and finalized.

## Two outputs I checked

### 1. Filter
- Input: `uv run budget filter data/transactions_valid.csv --month 2026-09 --category food`
- Expected: T003, T005 and T009, total 42.30 + 18.50 + 56.75 = 117.55 EUR (calculated by hand from the CSV)
- Actual: T003, T005, T009 shown, total 117.55 EUR.
- Correction: none

### 2. Invalid rows
- Input: `uv run budget analyze data/transactions_invalid.csv`
- Expected: only T101 and T102 valid, and 10 warnings, one per broken row (duplicate T102, date 2026-11-31, negative amount, ...)
- Actual: T101 and T102 kept as valid; 10 warnings printed with line numbers and reasons.
- Correction: none

## How it works, in my words

Monthly grouping -> First of all, the valid rows get a month column made from the date. Then the income and expenses are split, grouped by currency and month, and added up. Putting the two sides next to each other gives the balance for each month. Meanwhile EUR and USD stay separate the whole time.

Category percentage -> Only the expense rows are used. They get grouped by currency and category, then each category total is divided by the total of all expenses in that same currency and multiplied by 100. If a currency has no expenses at all, there is nothing to divide by, so it shows N/A.

Invalid-row handling -> Every check creates a true/false column. The first problem found for a row is written into a reason column. Rows that have a reason go into the invalid table; the others stay in the valid table. Nothing is deleted and the original file is never changed.