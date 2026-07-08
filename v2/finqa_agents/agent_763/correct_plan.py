import argparse
from pathlib import Path

# Import the public tools the agent will later use.  We must rely ONLY on
# the public interface defined in tools.py (no direct DB access here).
from tools import (
    get_foreign_cash_holding_on,
    absolute_difference,
)

# ---------------------------------------------------------------------------
# Hard-coded task-specific constants (dates to query) – these come from the
# question wording itself and therefore are available to the agent as well.
# ---------------------------------------------------------------------------
DATE_2007 = "2007-09-29"
DATE_2006 = "2006-09-30"


def compute_answer() -> float:
    """Retrieve the two amounts and compute the absolute change (in billions)."""
    amt_2007 = get_foreign_cash_holding_on(DATE_2007)
    amt_2006 = get_foreign_cash_holding_on(DATE_2006)

    return absolute_difference(amt_2007, amt_2006)


def main():
    parser = argparse.ArgumentParser(description="Compute the required change using tools")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_answer()

    # The expected answer is a single number (e.g., 2.4)
    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
