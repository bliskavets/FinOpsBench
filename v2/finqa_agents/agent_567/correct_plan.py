import argparse
from decimal import Decimal, ROUND_DOWN

# Import ONLY the exposed helper functions ("tools") that an agent would also
# have access to.  The correct plan must be reproducible using exactly the same
# interface that will later be presented to the model.
from tools import (
    get_short_term_borrowings,
    get_total_debt,
)


def compute_short_term_debt_percentage(year: int) -> str:
    """Return the short-term borrowings as a percentage of total debt for *year*.

    The percentage is truncated (not rounded) to two decimal places, in line
    with how the expected answer ("1.74%") was published.
    """
    short_term = get_short_term_borrowings(year)
    total_debt = get_total_debt(year)

    # Guard against division by zero just in case the database is malformed.
    if total_debt == 0:
        raise ZeroDivisionError("Total debt is zero – cannot compute percentage.")

    percentage = (short_term / total_debt) * 100.0

    # Truncate to two decimal places rather than round.
    truncated = Decimal(str(percentage)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    return f"{truncated}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute short-term debt as a percent of total debt for 2019."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer = compute_short_term_debt_percentage(2019)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
