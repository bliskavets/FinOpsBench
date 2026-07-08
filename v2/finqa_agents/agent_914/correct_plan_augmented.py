import argparse

from tools_augmented import (
    get_fiscal_year_id,
    get_income_statement_value,
    get_balance_sheet_value,
    compute_percentage,
)


def main():
    """Derive the Return on Assets (ROA) for fiscal-year 2010 using the
    augmented tool-chain.  The procedure intentionally mimics a realistic
    multi-hop reasoning workflow an autonomous agent would have to execute:

    1. Resolve the internal surrogate key for the calendar year 2010.
    2. Pull *Net Earnings (Loss)* from the income-statement table.
    3. Pull *Total Assets* from the balance-sheet table.
    4. Compute ROA = Net Earnings / Total Assets × 100 (rounded to 1 decimal).
    5. Emit the answer as a percentage with a trailing percent sign.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    target_year = 2010

    # Step-1: map calendar year to primary-key id
    fy_id = get_fiscal_year_id(target_year)

    # Step-2: fetch numerator (net earnings in millions USD)
    net_earnings = get_income_statement_value(fy_id, "Net Earnings (Loss)")

    # Step-3: fetch denominator (total assets in millions USD)
    total_assets = get_balance_sheet_value(fy_id, "Total Assets")

    # Step-4: compute Return on Assets percentage
    roa_pct = compute_percentage(net_earnings, total_assets, decimals=1)

    answer = f"{roa_pct}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
