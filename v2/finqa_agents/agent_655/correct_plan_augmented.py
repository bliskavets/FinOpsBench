import argparse
from typing import List, Union

from tools_augmented import (
    get_total_net_cash_financing,
    list_category_names,
    get_transactions_for_category,
    sum_amounts,
    absolute_value,
)


# ---------------------------------------------------------------------------
# Helper utilities (internal to the plan)
# ---------------------------------------------------------------------------

def _ensure_category_present(categories: List[str], target: str) -> None:
    """Defensive check making sure the required category exists.

    Raises an informative error if the category is missing, rather than
    producing a cryptic KeyError downstream.
    """
    if target not in categories:
        raise RuntimeError(f"Expected category '{target}' not found in DB. Available: {categories}")


# ---------------------------------------------------------------------------
# Core computation logic
# ---------------------------------------------------------------------------

def compute_share_repurchases_percentage(year: int = 2018) -> str:
    """Return the percentage of *net cash used for financing* that was allocated
    to **share repurchases** in the specified fiscal year.

    Multi-hop chain (mirrors how an agent should reason):
      1. Fetch the *signed* net cash figure for financing activities.
      2. Convert it to an absolute magnitude (we only care about size).
      3. List all available financing categories and confirm the one we need
         ("share_repurchases") exists – introduces an extra hop.
      4. Retrieve every individual transaction amount for that category.
      5. Sum the signed transactions, yielding the net cash outflow for share
         repurchases.  Convert to absolute magnitude.
      6. Compute the percentage and format to two decimal places.
    """

    # Step 1 – total net cash (signed, may be negative)
    signed_net_cash: float = get_total_net_cash_financing(year)

    # Step 2 – magnitude only (cash *used*)
    total_outflow: float = absolute_value(signed_net_cash)

    # Step 3 – make sure the category exists (adds reasoning hop)
    categories: List[str] = list_category_names()
    _ensure_category_present(categories, "share_repurchases")

    # Step 4 – pull granular transactions for share repurchases
    txn_amounts: List[Union[int, float]] = get_transactions_for_category(year, "share_repurchases")

    # Step 5 – aggregate and convert to magnitude of cash used
    signed_share_repurchases: float = sum_amounts(txn_amounts)
    share_repurchases_outflow: float = absolute_value(signed_share_repurchases)

    # Step 6 – compute percentage
    percentage: float = (share_repurchases_outflow / total_outflow) * 100.0
    return f"{percentage:.2f}%"


# ---------------------------------------------------------------------------
# CLI entry-point compliant with the evaluation harness
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2018 percent of net financing cash spent on share repurchases."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer string.")
    args = parser.parse_args()

    answer: str = compute_share_repurchases_percentage(year=2018)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()