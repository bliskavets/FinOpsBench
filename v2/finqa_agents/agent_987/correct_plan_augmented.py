import argparse
from tools_augmented import (
    list_risk_measures,
    get_risk_measure_id,
    list_asset_categories,
    get_asset_category_id,
    list_years_with_data,
    get_market_risk_amount_by_ids,
)


def select_measure(target_name: str) -> int:
    """Return the *id* of the risk-measure whose name matches *target_name*.
    Raises if the desired measure is not present so that mistakes surface
    loudly during evaluation.
    """
    measures = list_risk_measures()
    if target_name not in measures:
        raise ValueError(
            f"Risk measure '{target_name}' not available; got: {measures}"
        )
    meas_id = get_risk_measure_id(target_name)
    if meas_id is None:
        raise RuntimeError("Unexpected: risk measure name resolved to None ID.")
    return meas_id


def select_category_id(target_name: str) -> int:
    """Resolve *target_name* (e.g. 'Debt') → asset_categories.id, verifying
    first that the DB actually knows about the category.
    """
    cats = list_asset_categories()
    if target_name not in cats:
        raise ValueError(f"Asset category '{target_name}' not in DB; available: {cats}")
    cat_id = get_asset_category_id(target_name)
    if cat_id is None:
        raise RuntimeError("Unexpected: asset category name resolved to None ID.")
    return cat_id


def pick_reporting_year(preferred: int) -> int:
    """Return *preferred* if data for that calendar year exist."""
    years = list_years_with_data()
    if preferred not in years:
        raise ValueError(f"Year {preferred} not in DB; existing years: {years}")
    return preferred


def fetch_amount(category_id: int, year: int, measure_id: int) -> float:
    """Wrapper around get_market_risk_amount_by_ids with error handling."""
    amt = get_market_risk_amount_by_ids(
        category_id=category_id, year=year, risk_measure_id=measure_id
    )
    if amt is None:
        raise ValueError(
            f"No market-risk value for category_id={category_id}, year={year}, measure_id={measure_id}."
        )
    return amt


def compute_debt_to_equity_ratio(year: int) -> float:
    # 1. Identify relevant lookup IDs
    measure_id = select_measure("10pct_decline")
    debt_id = select_category_id("Debt")
    equity_id = select_category_id("Equity")

    # 2. Pull numeric values (in millions)
    debt_val = fetch_amount(debt_id, year, measure_id)
    equity_val = fetch_amount(equity_id, year, measure_id)

    # 3. Compute & round
    if equity_val == 0:
        raise ZeroDivisionError("Equity amount is zero; cannot divide.")
    ratio = debt_val / equity_val
    return round(ratio, 2)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2018 Debt-to-Equity ratio using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    year = pick_reporting_year(2018)
    ratio = compute_debt_to_equity_ratio(year)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
