import argparse
from typing import List

from tools import (
    list_security_categories,
    list_balance_sheet_dates,
    get_security_cost,
    get_security_market_value,
)

"""correct_plan.py – reference implementation that answers the question
"For the available-for-sale securities, what is the unrealized gain or loss at
March 31, 2005?".

The script intentionally mimics how an agent *could* reason with the provided
high-level tools rather than hard-coding any domain knowledge:

1. Discover which investment security categories exist in the database.
2. Pick the one that matches (case-insensitively) the textual phrase
   "available-for-sale".
3. Retrieve all balance-sheet dates for that category and pick the one that
   corresponds to fiscal year-end 2005 (31-Mar-2005).
4. Fetch the amortised cost and the fair market value for that category/date.
5. Compute the unrealised gain / loss (cost – market value).

The result is written to the path specified with --output as a plain string.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _select_category(categories: List[str]) -> str:
    """Return the category that contains the substring "available-for-sale".
    Raise if not found (which should never happen for the synthetic DB)."""
    for cat in categories:
        if "available-for-sale".lower() in cat.lower():
            return cat
    raise ValueError("No 'available-for-sale' category discovered in DB")


def _select_bs_date(dates: List[str]) -> str:
    """From a list of ISO dates (YYYY-MM-DD) pick the one for 31-Mar-2005."""
    target = "2005-03-31"
    try:
        return next(d for d in dates if d == target)
    except StopIteration:
        raise ValueError(f"Balance-sheet date {target} not found for category")

###############################################################################
# Main                                                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute unrealised gain/loss for AFS securities @31-Mar-2005")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1 – discover categories and pick the one we need
    categories = list_security_categories()
    afs_category = _select_category(categories)

    # Step 2 – list dates for that category and pick 2005-03-31
    bs_dates = list_balance_sheet_dates(afs_category)
    date_2005 = _select_bs_date(bs_dates)

    # Step 3 – fetch cost & market value
    cost = get_security_cost(afs_category, date_2005)
    market_value = get_security_market_value(afs_category, date_2005)

    # Step 4 – compute unrealised gain/loss
    unrealised = cost - market_value

    # Step 5 – persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(unrealised))


if __name__ == "__main__":  # pragma: no cover
    main()