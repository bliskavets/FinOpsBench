import argparse
from tools import (
    get_cash_from_stock_option_exercises,
    compute_ratio,
    list_years_with_stock_option_cash,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of cash received from stock-option exercises: 2013 / 2012"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover what years are available in the database (demonstrates
    #    multi-hop usage even though we already know the relevant years).
    # ------------------------------------------------------------------
    years_available = list_years_with_stock_option_cash()
    if 2013 not in years_available or 2012 not in years_available:
        raise ValueError("Required years (2013, 2012) are missing from database")

    # ------------------------------------------------------------------
    # 2. Retrieve cash received (USD millions) for each year via the tool.
    # ------------------------------------------------------------------
    cash_2013 = get_cash_from_stock_option_exercises(2013)
    cash_2012 = get_cash_from_stock_option_exercises(2012)

    if cash_2013 is None or cash_2012 is None:
        raise ValueError("Unable to retrieve cash values for the required years")

    # ------------------------------------------------------------------
    # 3. Compute the ratio using the helper tool that formats the result.
    # ------------------------------------------------------------------
    answer = compute_ratio(cash_2013, cash_2012, decimals=2)

    # ------------------------------------------------------------------
    # 4. Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()