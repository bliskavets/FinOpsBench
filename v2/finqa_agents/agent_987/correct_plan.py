import argparse
from tools import (
    list_available_years,
    list_asset_categories_for_year,
    get_market_risk_amount,
)


def pick_reporting_year(preferred: int) -> int:
    """Return *preferred* if it exists in DB, otherwise raise.

    Having this helper shows how an agent might first discover the set of years
    and then decide which one to investigate further (multi-hop path).
    """
    years = list_available_years()
    if preferred not in years:
        raise ValueError(f"Requested year {preferred} not in database; available: {years}")
    return preferred


def fetch_equity_and_debt(year: int):
    """Retrieve the Equity and Debt figures (in millions) for *year*."""
    # Discover which categories exist for the given year.
    categories = list_asset_categories_for_year(year)

    # Make the name matching case-insensitive just in case.
    debt_name = next((c for c in categories if c.lower() == "debt"), None)
    equity_name = next((c for c in categories if c.lower() == "equity"), None)

    if debt_name is None or equity_name is None:
        raise ValueError(f"Could not find both Debt and Equity rows for {year}. Found categories: {categories}")

    debt_value = get_market_risk_amount(debt_name, year)
    equity_value = get_market_risk_amount(equity_name, year)

    if debt_value is None or equity_value is None:
        raise ValueError("Database returned None for debt or equity value – data incomplete.")

    return debt_value, equity_value


def compute_debt_to_equity_ratio(year: int) -> float:
    """Compute (Debt / Equity) rounded to two decimals for *year*."""
    debt, equity = fetch_equity_and_debt(year)
    if equity == 0:
        raise ZeroDivisionError("Equity value is zero – cannot compute ratio.")
    ratio = debt / equity
    return round(ratio, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute the debt-to-equity ratio for a given year using provided tools.")
    parser.add_argument("--output", required=True, help="File path where the final answer will be written.")
    args = parser.parse_args()

    # 1. Decide which reporting year we are interested in (the question asks for 2018).
    year_of_interest = pick_reporting_year(2018)

    # 2–3. Gather needed figures and compute ratio.
    ratio = compute_debt_to_equity_ratio(year_of_interest)

    # 4. Persist answer as plain text.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()
