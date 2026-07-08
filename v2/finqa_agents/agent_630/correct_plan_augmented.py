import argparse

from tools_augmented import (
    search_adjustment_types,
    get_adjustment_amount,
    compute_percent_change,
)


def main():
    """Compute the required percentage increase using the *augmented* tool-set.

    Steps followed:
        1. Discover the exact adjustment-type name that corresponds to the
           discounting of A&E liabilities by keyword search.
        2. Retrieve the recorded amounts for 2008 and 2009 for that adjustment.
        3. Compute the percentage change (rounded to one decimal place).
    """

    parser = argparse.ArgumentParser(
        description="Derive % increase in statutory capital & surplus due to A&E liability discount (2008→2009)."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step-1: Locate the adjustment type by fuzzy keyword search            
    # ---------------------------------------------------------------------
    matches = search_adjustment_types("a&e")
    if not matches:
        raise RuntimeError("No adjustment type containing 'a&e' found in DB.")

    # In our dataset we expect a single canonical entry: "A&E liabilities discount"
    adjustment_name = matches[0]

    # ---------------------------------------------------------------------
    # Step-2: Fetch the quantitative figures for the two comparative years
    # ---------------------------------------------------------------------
    amount_2008 = get_adjustment_amount(2008, adjustment_name)
    amount_2009 = get_adjustment_amount(2009, adjustment_name)

    # ---------------------------------------------------------------------
    # Step-3: Convert to percentage change                                   
    # ---------------------------------------------------------------------
    answer = compute_percent_change(amount_2008, amount_2009, precision=1)

    # Persist answer so downstream harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
