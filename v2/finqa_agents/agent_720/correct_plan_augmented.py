import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    list_asset_classes,
    list_calendar_years,
    get_asset_class_id,
    get_year_id,
    get_yearly_amount,
    conservative_average,
)

# ---------------------------------------------------------------------------
# Domain constants for this specific question
# ---------------------------------------------------------------------------
ASSET_NAME = "alternative investments"
TARGET_YEARS = [2017, 2016, 2015]


def fetch_yearly_amounts(asset_name: str, years: List[int]) -> List[int]:
    """Retrieve yearly AUS figures (in billions) for the given asset & years."""

    # 1. Validate asset class & obtain its surrogate key
    available_assets = list_asset_classes()
    if asset_name not in available_assets:
        raise ValueError(f"Asset class '{asset_name}' not found in DB.")
    asset_id = get_asset_class_id(asset_name)

    # 2. Validate calendar years & convert to surrogate keys
    available_years = set(list_calendar_years())
    amounts: List[int] = []
    for yr in years:
        if yr not in available_years:
            raise ValueError(f"Calendar year {yr} missing from database.")
        year_id = get_year_id(yr)
        amt = get_yearly_amount(asset_id, year_id)
        amounts.append(int(round(amt)))  # store as integer billions
    return amounts


def main():
    parser = argparse.ArgumentParser(description="Compute Goldman-style conservative average for alternative investments.")
    parser.add_argument("--output", required=True, help="Path to file where the final answer will be stored.")
    args = parser.parse_args()

    # Retrieve data & compute answer
    alt_investment_values = fetch_yearly_amounts(ASSET_NAME, TARGET_YEARS)
    answer = conservative_average(alt_investment_values)

    # Persist result
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()