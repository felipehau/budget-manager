"""Command-line interface: reads arguments, calls the services, prints results.

Examples:
    uv run budget add expense 18.5 --category food
    uv run budget list --month 2026-09
    uv run budget summary
    uv run budget undo
    uv run budget --file data/sample_transactions.csv list
"""

import argparse
import sys

from budget_manager import services, storage

DEFAULT_FILE = "data/transactions.csv"


def build_parser():
    """Define the commands, arguments and help text."""
    parser = argparse.ArgumentParser(prog="budget", description="Personal budget manager.")
    parser.add_argument("--file", default=DEFAULT_FILE, help=f"CSV data file (default: {DEFAULT_FILE})")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a transaction")
    add.add_argument("kind", help="expense or income")
    add.add_argument("amount", help="positive number, e.g. 18.5")
    add.add_argument("--category", default="other", help="e.g. food, transport, salary (default: other)")
    add.add_argument("--date", default=None, help="YYYY-MM-DD (default: today)")
    add.add_argument("--currency", default="EUR", help="ISO code (default: EUR)")

    show = commands.add_parser("list", help="list transactions")
    show.add_argument("--kind", default=None, help="expense or income")
    show.add_argument("--category", default=None, help="e.g. food")
    show.add_argument("--month", default=None, help="YYYY-MM, e.g. 2026-09")

    summary = commands.add_parser("summary", help="show income, expenses and balance")
    summary.add_argument("--month", default=None, help="YYYY-MM, e.g. 2026-09")
    commands.add_parser("undo", help="remove the last transaction (also from the file)")
    return parser


def print_error(message):
    """Errors go to stderr, so normal output on stdout stays clean."""
    print(f"error: {message}", file=sys.stderr)


def main(argv=None):
    """Run one command. Returns the exit code: 0 = success, 1 = error."""
    args = build_parser().parse_args(argv)

    transactions, load_errors = storage.load_transactions(args.file)
    for message in load_errors:
        print(f"warning: {args.file} {message}", file=sys.stderr)

    if args.command == "add":
        if load_errors:
            print_error("fix the invalid rows above before adding, so no data is lost on save.")
            return 1
        try:
            tx = services.add_transaction(
                transactions, args.kind, args.category, args.amount, args.date, args.currency
            )
        except ValueError as error:
            print_error(error)
            return 1
        storage.save_transactions(args.file, transactions)
        print(f"Added {tx.id}: {tx.kind} {tx.amount:.2f} {tx.currency} ({tx.category}) on {tx.date}")

    elif args.command == "list":
        selected = services.filter_transactions(transactions, args.kind, args.category, args.month)
        if len(selected) == 0:
            print("No transactions found.")
        for tx in selected:
            print(f"{tx.id}  {tx.date}  {tx.kind:<7}  {tx.category:<13}  {tx.amount:>9.2f} {tx.currency}")

    elif args.command == "summary":
        selected = services.filter_transactions(transactions, month=args.month)
        result = services.summarize(selected)
        print(f"Income:   {result['income']:>9.2f}")
        print(f"Expenses: {result['expenses']:>9.2f}")
        print(f"Balance:  {result['balance']:>9.2f}")
        for category, total in sorted(result["by_category"].items()):
            print(f"  {category:<13} {total:>9.2f}")

    elif args.command == "undo":
        if load_errors:
            print_error("fix the invalid rows above before undoing, so no data is lost on save.")
            return 1
        try:
            tx = services.undo_last(transactions)
        except ValueError as error:
            print_error(error)
            return 1
        storage.save_transactions(args.file, transactions)
        print(f"Removed {tx.id}: {tx.kind} {tx.amount:.2f} {tx.currency} ({tx.category})")

    return 0


if __name__ == "__main__":
    sys.exit(main())
