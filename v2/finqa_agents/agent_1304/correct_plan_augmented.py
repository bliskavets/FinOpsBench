import argparse

from tools_augmented import (
    get_fiscal_year_id,
    get_ratio_type_id,
    fetch_capital_ratio_by_ids,
    compute_difference,
    format_percentage,
)

def derive_tier1_change() -> str:
    """Compute the change in Tier-1 capital ratio between 2008 and 2009.

    The augmented DB introduces indirection via surrogate IDs, so the path is:
      1. Resolve calendar years → internal `year_id`s.
      2. Resolve the ratio code "tier_1_capital" → `ratio_type_id`.
      3. Obtain the numeric ratios through the bridge table.
      4. Difference & pretty-print.
    """
    # Step 1: translate years to primary-key IDs
    year2008_id = get_fiscal_year_id(2008)
    year2009_id = get_fiscal_year_id(2009)

    # Step 2: translate ratio code to its ID
    tier1_type_id = get_ratio_type_id("tier_1_capital")

    # Step 3: fetch numeric values
    ratio_2008 = fetch_capital_ratio_by_ids(year2008_id, tier1_type_id)
    ratio_2009 = fetch_capital_ratio_by_ids(year2009_id, tier1_type_id)

    # Step 4: compute change and format
    delta = compute_difference(ratio_2009, ratio_2008)
    return format_percentage(delta)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the change in Tier 1 capital ratio between 2008 and 2009 using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = derive_tier1_change()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
