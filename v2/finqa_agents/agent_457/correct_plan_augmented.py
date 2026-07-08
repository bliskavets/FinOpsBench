import argparse
from tools_augmented import (
    get_goodwill_on_date,
    get_fair_value_percent_on_date,
    multiply_numbers,
)

# ---------------------------------------------------------------------------
# Constants specific to the question ----------------------------------------
# ---------------------------------------------------------------------------

REPORTING_UNIT = "EMEA Regional Consumer Banking"
VALUATION_DATE = "2010-12-31"  # balance-sheet / test date referenced in scenario


# ---------------------------------------------------------------------------
# Main deterministic solution ------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    """Derive the fair-value amount (in millions of USD) for the chosen
    reporting unit by orchestrating the exposed tools.

    Logical steps mirrored below:
      1. Pull the goodwill amount that was recorded on the relevant date.
      2. Retrieve the fair-value-to-book *percentage* observed during the
         impairment test on that same date.
      3. Multiply the two figures to reconstruct the fair value amount.
      4. Persist the resulting integer as plain text.
    """

    parser = argparse.ArgumentParser(
        description="Compute fair value (augmented plan) for a reporting unit using tool abstractions."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Step 1 – obtain goodwill figure (million USD)
    goodwill_mln = get_goodwill_on_date(REPORTING_UNIT, VALUATION_DATE)

    # Step 2 – obtain corresponding fair-value percentage
    percent = get_fair_value_percent_on_date(REPORTING_UNIT, VALUATION_DATE)

    # Step 3 – arithmetic combination via dedicated helper tool
    fair_value_mln = multiply_numbers(goodwill_mln, percent)

    # Step 4 – output
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(fair_value_mln))


if __name__ == "__main__":
    main()
