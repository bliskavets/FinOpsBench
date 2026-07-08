import argparse
from pathlib import Path

from tools_augmented import (
    list_period_ids_between,
    compute_cash_outflow,
    usd_to_millions,
)

###############################################################################
# correct_plan_augmented.py
###############################################################################
# Using ONLY the public helpers from tools_augmented.py, this script reproduces
# the disclosure figure:
#     "total cash outflow for stock repurchase in the last three months of 2018"
#
# The relevant fiscal periods are those that *start on or after* 2018-09-30 and
# *end on or before* 2018-12-29.  The augmented database contains exactly three
# such periods.  We proceed in three logical steps:
#   1. Discover the period identifiers that fall entirely inside the date span
#      2018-09-30 … 2018-12-29.
#   2. For every period_id, obtain the actual cash spent (shares × price).
#   3. Aggregate and convert the grand total from USD to millions of USD.
###############################################################################

START_DATE = "2018-09-30"
END_DATE = "2018-12-29"  # inclusive


def _compute_total_cash_usd() -> float:
    """Aggregate cash outflow (in *USD*) across all target periods."""
    total = 0.0
    for pid in list_period_ids_between(START_DATE, END_DATE):
        total += compute_cash_outflow(pid)
    return total


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate total cash outflow for share repurchases (millions USD)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the final answer will be written.",
    )
    args = parser.parse_args()

    total_usd = _compute_total_cash_usd()
    total_millions = usd_to_millions(total_usd)

    # Company discloses the figure rounded to one decimal place.
    answer_str = f"{total_millions:.1f}"

    Path(args.output).write_text(answer_str, encoding="utf-8")


if __name__ == "__main__":
    main()
