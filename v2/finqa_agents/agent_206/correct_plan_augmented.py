import argparse

from tools_augmented import (
    list_asset_names,
    get_asset_id,
    get_latest_valuation,
    get_useful_life_years,
    compute_straight_line_amortisation,
)


def identify_target_asset() -> str:
    """Return the exact asset name the question refers to.

    The natural-language question says: "what is the yearly amortization
    expense related acquired technology?"  We therefore look for an asset
    whose name (case-insensitive) matches "acquired technology".
    """
    for asset in list_asset_names():
        if asset.lower() == "acquired technology":
            return asset
    raise ValueError("Could not locate 'acquired technology' in asset list.")


def fetch_inputs(asset_name: str) -> tuple[float, float]:
    """Retrieve the inputs required for the amortisation calculation.

    Returns (fair_value_thousands, useful_life_years).
    """
    asset_id = get_asset_id(asset_name)

    # Multi-hop path: first retrieve latest valuation, then useful life.
    _valuation_date, fair_value_thousands = get_latest_valuation(asset_id)
    useful_life_years = get_useful_life_years(asset_id)
    return fair_value_thousands, useful_life_years


def compute_yearly_expense(fv_thousands: float, life_years: float) -> float:
    """Wrapper around the helper tool for clarity."""
    return compute_straight_line_amortisation(fv_thousands, life_years)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1. Determine which asset the question targets.
    asset_name = identify_target_asset()

    # 2. Gather numerical inputs via separate tool calls (multi-hop).
    fair_value_k, useful_life = fetch_inputs(asset_name)

    # 3. Compute yearly straight-line amortisation (in thousands of USD).
    yearly_expense = compute_yearly_expense(fair_value_k, useful_life)

    # 4. Persist answer as plain string so evaluators can read it back.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(yearly_expense))


if __name__ == "__main__":
    main()
