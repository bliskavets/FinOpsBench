import argparse
from tools import (
    list_asset_categories_with_amounts,
    is_asset_category_deductible,
    get_total_assets_amount,
)


def compute_percent_deductible(acquisition_name: str) -> str:
    """Return the percentage of assets that are deductible for tax purposes.

    The percentage is returned as a string formatted with one decimal place
    followed by a percent sign (e.g. "40.5%").
    """
    # 1. Get the full list of (category, amount) for the acquisition
    categories_with_amounts = list_asset_categories_with_amounts(acquisition_name)

    # 2. Filter those categories that are deductible and sum the amounts
    deductible_total = 0.0
    for category_name, amount in categories_with_amounts:
        if is_asset_category_deductible(category_name):
            deductible_total += amount

    # 3. Get the grand-total of assets acquired
    total_assets = get_total_assets_amount(acquisition_name)

    if total_assets == 0:
        raise ValueError(f"No asset data found for acquisition '{acquisition_name}'.")

    # 4. Calculate the percentage
    percent = (deductible_total / total_assets) * 100

    # 5. Format with one decimal place
    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan: compute percent of deductible assets for a given acquisition.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    parser.add_argument("--acquisition_name", default="PayPros", help="Name of the acquisition to analyse (default: PayPros)")
    args = parser.parse_args()

    answer = compute_percent_deductible(args.acquisition_name)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()