import argparse

from tools import (
    list_available_intangible_assets,
    fetch_asset_fair_value_thousands,
    fetch_useful_life_years,
)


def choose_target_asset() -> str:
    """Return the name of the asset that the question refers to.

    For this simple scenario we look for the exact phrasing used in the
    question ("acquired technology").  In a more realistic setting, we
    might perform fuzzy matching over ``list_available_intangible_assets``.
    """
    assets = list_available_intangible_assets()
    for asset in assets:
        if asset.lower() == "acquired technology":
            return asset
    raise ValueError("Target asset 'acquired technology' not found in database.")


def compute_yearly_amortization(asset_name: str) -> float:
    """Straight-line yearly amortization expense (thousands USD)."""
    fair_value = fetch_asset_fair_value_thousands(asset_name)
    useful_life = fetch_useful_life_years(asset_name)
    return fair_value / useful_life


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: decide which asset the question is about
    target_asset = choose_target_asset()

    # Step 2: pull required numerical inputs via tools
    yearly_expense = compute_yearly_amortization(target_asset)

    # Step 3: persist answer as plain string so the evaluation script can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(yearly_expense))


if __name__ == "__main__":
    main()