import argparse
import re

from tools_augmented import (
    list_categories,
    get_amount_for_category,
    compute_percentage_change,
)


def _find_december_31_category() -> str:
    """Find the exact category description that represents the year-end balance.

    The augmented schema hides the wording inside the Category table.  To stay
    stable against wording tweaks (for instance different capitalisation), we
    perform a case-insensitive search for the key phrase *"balance at december 31"*.
    """
    needle = "balance at december 31"
    for desc in list_categories():
        if needle in desc.lower():
            return desc
    # If we arrive here the DB schema changed in an incompatible fashion.
    raise RuntimeError("Could not locate the December 31 balance category in the database.")


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage change in unrecognised tax benefits between 2017 and 2018 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Discover the appropriate category name via introspection.
    # ------------------------------------------------------------------
    dec31_category = _find_december_31_category()

    # ------------------------------------------------------------------
    # Step 2: Fetch the relevant numeric balances.
    # ------------------------------------------------------------------
    balance_2017 = get_amount_for_category(2017, dec31_category)
    balance_2018 = get_amount_for_category(2018, dec31_category)

    # ------------------------------------------------------------------
    # Step 3: Compute the required percentage change.
    # ------------------------------------------------------------------
    answer = compute_percentage_change(balance_2017, balance_2018)

    # ------------------------------------------------------------------
    # Step 4: Persist & return.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    main()