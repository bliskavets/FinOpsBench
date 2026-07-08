import argparse

# Import augmented toolset functions
from tools_augmented import (
    list_available_financial_categories,
    get_category_code_by_description,
    get_fx_impact,
    compute_difference,
)


def main():
    """Derive the 2015 unfavourable FX impact on operating expenses using the
    richer, augmented tool chain and store the result in --output.
    The reasoning path is intentionally multi-hop:
      1. Inspect human-readable financial categories (noise / discovery).
      2. Map the descriptions we actually need ("Revenue" and "Net earnings") to
         their canonical category *codes* (e.g. "REV", "NET").
      3. Query the unfavourable FX impacts for each category in 2015.
      4. Compute RevenueImpact − NetEarningsImpact = OperatingExpenseImpact.
    """
    parser = argparse.ArgumentParser(
        description="Compute 2015 operating-expense FX impact via augmented tools",
    )
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    target_year = 2015

    # ------------------------------------------------------------------
    # 1) (Optional) Discover what categories exist – demonstrates the list tool
    # ------------------------------------------------------------------
    _ = list_available_financial_categories()  # value unused further; just a hop

    # ------------------------------------------------------------------
    # 2) Translate human-readable descriptions → internal codes
    # ------------------------------------------------------------------
    revenue_code = get_category_code_by_description("Revenue")
    net_code = get_category_code_by_description("Net earnings")

    # ------------------------------------------------------------------
    # 3) Obtain the unfavourable FX impacts for 2015
    # ------------------------------------------------------------------
    revenue_fx_impact = get_fx_impact(target_year, revenue_code, direction="unfavourable")
    net_fx_impact = get_fx_impact(target_year, net_code, direction="unfavourable")

    # ------------------------------------------------------------------
    # 4) Derive operating-expense impact = Revenue − Net Earnings
    # ------------------------------------------------------------------
    operating_expense_fx_impact = compute_difference(revenue_fx_impact, net_fx_impact)

    # Persist result
    with open(args.output, "w") as fh:
        fh.write(str(operating_expense_fx_impact))


if __name__ == "__main__":
    main()
