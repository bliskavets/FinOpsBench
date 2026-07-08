import argparse

from tools import (
    get_total_amount_for_obligation,
    get_obligation_amount_for_timeframe,
)


def compute_current_portion_percentage() -> str:
    """Return the percentage of long-term debt classified as current liabilities.

    The balance-sheet classification of "current portion of long-term debt" refers to
    the amount of long-term debt that is due within the next fiscal year.  From the
    contractual-obligations disclosure this corresponds to the 2013-2014 bucket
    (amount coming due during 2013) because the disclosure itself is dated
    12-31-2011.  Therefore:
        percentage = amount_due_2013-2014 / total_long_term_debt * 100
    The result is rounded to one decimal place and returned with a percent sign.
    """
    total_debt = get_total_amount_for_obligation("long-term debt")
    amt_due_next_year = get_obligation_amount_for_timeframe("long-term debt", "2013-2014")

    if total_debt == 0:
        raise ValueError("Total debt is zero – cannot compute percentage.")

    pct = round(amt_due_next_year / total_debt * 100, 1)
    return f"{pct}%"


def main(output_path: str):
    answer = compute_current_portion_percentage()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    main(args.output)
