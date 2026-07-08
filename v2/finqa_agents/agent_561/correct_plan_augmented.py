import argparse

from tools_augmented import (
    find_fiscal_year_id,
    get_component_amount,
    compute_difference,
)


# ---------------------------------------------------------------------------
# Correct plan (augmented environment)
# ---------------------------------------------------------------------------
# Steps the script follows:
#   1. Resolve Synopsys’ ticker (hard-coded "SNPS") for the two fiscal years
#      2010 and 2011 into their internal primary-key identifiers (fy_id).
#   2. For each fy_id, fetch the closing_balance component, which represents
#      the goodwill & intangible-asset balance at 31-Oct-<year> (in thousands).
#   3. Compute the net change by subtracting the 2010 closing balance from the
#      2011 closing balance.
#   4. Persist the integer result to the file designated via --output.
# ---------------------------------------------------------------------------

COMPANY_TICKER = "SNPS"  # Synopsys, Inc.


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute net change in goodwill & intangible assets (augmented DB)."
    )
    parser.add_argument(
        "--output", required=True, help="Path where the computed answer should be written."
    )
    args = parser.parse_args()

    # Step 1: map (ticker, year) → fy_id
    fy_2010 = find_fiscal_year_id(COMPANY_TICKER, 2010)
    fy_2011 = find_fiscal_year_id(COMPANY_TICKER, 2011)

    # Step 2: retrieve closing balances (in thousands of USD)
    bal_2010 = get_component_amount(fy_2010, "closing_balance")
    bal_2011 = get_component_amount(fy_2011, "closing_balance")

    # Step 3: compute net change
    net_change = compute_difference(bal_2011, bal_2010)

    # Step 4: write out result exactly as integer string
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
