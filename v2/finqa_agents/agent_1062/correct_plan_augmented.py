import argparse
from pathlib import Path

# Import only the tools that are available to an agent in the augmented setup
from tools_augmented import (
    fetch_balance_sheet_line_item,
    compute_total_debt,
    compute_liquid_assets,
    calculate_ratio,
)


def main(output_path: Path):
    """Execute the multi-hop plan using the augmented tool set to obtain
    the ratio of total debt to cash & equivalents for 3M in fiscal-year 2007.

    Plan (explicit):
    1. Pull individual line items from the balance sheet via the generic
       `fetch_balance_sheet_line_item` tool.  Four separate calls are needed.
    2. Use helper aggregation tools to consolidate them into the two composite
       figures we actually care about (total debt, total liquid assets).
    3. Compute the final ratio and persist it.
    """

    company = "3M"
    year = 2007

    # --- Step 1: Gather primitives ---
    short_term_debt = fetch_balance_sheet_line_item(company, year, "short_term_debt")
    long_term_debt = fetch_balance_sheet_line_item(company, year, "long_term_debt")
    cash_equiv = fetch_balance_sheet_line_item(company, year, "cash_equivalents")
    marketable_sec = fetch_balance_sheet_line_item(company, year, "marketable_securities")

    # --- Step 2: Aggregate ---
    total_debt = compute_total_debt(short_term_debt, long_term_debt)
    total_liquid_assets = compute_liquid_assets(cash_equiv, marketable_sec)

    # --- Step 3: Ratio ---
    ratio = calculate_ratio(total_debt, total_liquid_assets, decimal_places=2)

    # --- Step 4: Output ---
    with open(output_path, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Derive the debt-to-cash ratio for 3M (2007) using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    main(Path(args.output))