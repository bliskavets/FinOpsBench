import argparse

from tools_augmented import (
    list_asset_ids_by_year_and_type,
    get_asset_valuation,
    get_asset_metric,
)


def compute_total_net_assets_for_year(year: int) -> float:
    """Compute company-wide total net assets (in millions USD) for a given year.

    Logic chain:
        1. Identify the asset_id(s) that correspond to foreign-currency-denominated
           net assets for the target year.
        2. Obtain that asset’s valuation (in millions).
        3. Obtain the percentage that valuation represents of TOTAL net assets.
        4. Re-arrange: total = valuation / (percentage / 100).
    """

    # Step 1 ─ pick the foreign currency net-asset entry for the given year
    asset_ids = list_asset_ids_by_year_and_type(year, "foreign_currency_net_assets")
    if not asset_ids:
        raise ValueError(f"No foreign-currency net-asset entry found for {year}.")

    # In this synthetic dataset we expect **one** relevant row; if multiple exist,
    # pick the first (they should be equivalent for this task).
    fc_asset_id = asset_ids[0]

    # Step 2 – valuation in millions
    valuation_mil = get_asset_valuation(fc_asset_id)

    # Step 3 – percentage of total
    percentage_of_total = get_asset_metric(fc_asset_id, "percentage_of_total")

    if percentage_of_total == 0:
        raise ValueError("Percentage of total net assets cannot be zero.")

    # Step 4 – compute total net assets
    total_net_assets_mil = valuation_mil / (percentage_of_total / 100.0)
    return total_net_assets_mil


def main():
    parser = argparse.ArgumentParser(
        description="Derive total net assets for 2008 using the augmented toolset and write to --output file."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    result_mil = compute_total_net_assets_for_year(2008)

    # Format with a single decimal place to match the reference answer style
    answer_str = f"{result_mil:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
