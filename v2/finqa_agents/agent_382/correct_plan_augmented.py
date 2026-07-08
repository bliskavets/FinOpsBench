import argparse
from tools_augmented import (
    list_acquisition_asset_allocations,
    get_acquisition_jurisdiction,
    is_asset_category_deductible_in_jurisdiction,
    get_currency_to_usd_rate,
)


def compute_percent_deductible(acquisition_name: str) -> str:
    """Compute percentage of tax-deductible assets for a given acquisition.

    Steps:
    1. Pull all asset allocations (amount + currency + category).
    2. Convert every amount to USD using FX rates provided by the DB.
    3. Determine the acquisition jurisdiction.
    4. Apply jurisdiction-specific tax rules to decide which categories
       are deductible.
    5. Sum deductible USD amounts and divide by total USD assets.
    6. Return percentage formatted with one decimal place and a trailing "%".
    """

    # 1. Detailed allocations
    allocations = list_acquisition_asset_allocations(acquisition_name)
    if not allocations:
        raise ValueError(f"No allocations found for acquisition '{acquisition_name}'.")

    # 2. Convert to USD and build structures
    total_usd = 0.0
    allocations_usd = []  # list of tuples (category, amount_usd)
    for row in allocations:
        rate = get_currency_to_usd_rate(row["currency"])
        if rate == 0:
            raise ValueError(f"FX rate for currency {row['currency']} not found or zero.")
        amt_usd = row["amount"] * rate
        allocations_usd.append((row["category"], amt_usd))
        total_usd += amt_usd

    # 3. Jurisdiction
    jurisdiction = get_acquisition_jurisdiction(acquisition_name)
    if not jurisdiction:
        raise ValueError(f"Jurisdiction for acquisition '{acquisition_name}' not found.")

    # 4. Determine deductible amounts
    deductible_usd = 0.0
    for category, amt_usd in allocations_usd:
        if is_asset_category_deductible_in_jurisdiction(category, jurisdiction):
            deductible_usd += amt_usd

    # 5. Compute percentage
    if total_usd == 0:
        raise ValueError("Total asset amount is zero – cannot compute percentage.")
    percent = (deductible_usd / total_usd) * 100

    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan (augmented): compute percent of deductible assets for an acquisition.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    parser.add_argument("--acquisition_name", default="PayPros", help="Acquisition name to analyse (default: PayPros)")
    args = parser.parse_args()

    answer = compute_percent_deductible(args.acquisition_name)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()