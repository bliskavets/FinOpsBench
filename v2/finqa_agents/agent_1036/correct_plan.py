import argparse
from tools import get_latest_report_year, get_expense_amount, calculate_percentage


def _scalar(value):
    """Utility to coerce single-element tuples coming from buggy tool into scalars."""
    # The original `get_expense_amount` currently returns a 1-element tuple
    # (because the helper did not unpack the SQL row).  Guard against both
    # possibilities so the plan works even if the tool is later fixed.
    if isinstance(value, tuple):
        # expected shape -> (amount_mil,)
        return value[0]
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Determine the most recent fiscal year present in the DB
    latest_year = get_latest_report_year()

    # 2️⃣  Fetch FDIC and Legal expenses for that year
    fdic_expense_raw = get_expense_amount(latest_year, "fdic")
    legal_expense_raw = get_expense_amount(latest_year, "legal")

    # 3️⃣  Coerce to scalars (in case the underlying tool returns tuples)
    fdic_expense = _scalar(fdic_expense_raw)
    legal_expense = _scalar(legal_expense_raw)

    # 4️⃣  Compute the percentage (FDIC as % of Legal)
    answer = calculate_percentage(fdic_expense, legal_expense)

    # 5️⃣  Persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
