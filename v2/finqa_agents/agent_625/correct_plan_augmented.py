import argparse
from typing import List

from tools_augmented import (
    list_all_security_categories,
    get_category_id,
    list_all_balance_sheet_dates,
    get_balance_sheet_date_id,
    get_security_cost_by_ids,
    get_security_market_value_by_ids,
)

"""correct_plan_augmented.py – reference end-to-end solution that retrieves the
unrealised gain / loss for the *available-for-sale* securities portfolio at
31-Mar-2005 using ONLY the public API provided in tools_augmented.py.

The reasoning path is deliberately multi-hop so that an agent must chain
several tool calls in the correct order:

  1. Discover which categories exist → pick the one whose name contains the
     phrase "available-for-sale".
  2. Convert that category *name* into its internal primary-key id.
  3. Discover which balance-sheet dates exist → pick the one equal to
     "2005-03-31".
  4. Convert the chosen date string into its internal primary-key id.
  5. Fetch *cost* and *market value* for the (category_id, date_id) pair.
  6. Compute unrealised gain / loss = cost – market_value.

The final answer is written (as a plain string) to the path passed via
--output so that the evaluation harness can compare it with an agent’s
response.
"""

###############################################################################
# Helper utilities                                                            #
###############################################################################

def _pick_available_for_sale(cat_names: List[str]) -> str:
    """Return the element from *cat_names* that contains the substring
    "available-for-sale" (case-insensitive). Raise if not found – that would
    indicate the synthetic DB was not generated correctly."""
    for name in cat_names:
        if "available-for-sale" in name.lower():
            return name
    raise ValueError("No category matching 'available-for-sale' found")


def _pick_target_date(all_dates: List[str]) -> str:
    """Pick exactly the ISO date string "2005-03-31" from *all_dates*."""
    target = "2005-03-31"
    if target in all_dates:
        return target
    raise ValueError(f"Expected balance-sheet date {target} not present in DB")

###############################################################################
# Main                                                                        #
###############################################################################

def main() -> None:  # pragma: no cover – invoked as script
    parser = argparse.ArgumentParser(description="Compute unrealised gain/loss for AFS portfolio at 31-Mar-2005")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    # Step 1 – discover categories
    categories = list_all_security_categories()
    afs_name = _pick_available_for_sale(categories)
    category_id = get_category_id(afs_name)

    # Step 2 – discover dates
    all_dates = list_all_balance_sheet_dates()
    target_date = _pick_target_date(all_dates)
    date_id = get_balance_sheet_date_id(target_date)

    # Step 3 – fetch numbers & compute
    cost = get_security_cost_by_ids(category_id, date_id)
    market_value = get_security_market_value_by_ids(category_id, date_id)
    unrealised = cost - market_value  # should evaluate to 0

    # Step 4 – persist
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(unrealised))


if __name__ == "__main__":
    main()  # pragma: no cover