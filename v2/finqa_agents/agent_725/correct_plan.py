import argparse
from typing import List

# Import tools from tools.py
from tools import (
    get_available_years_for_metric,
    get_metric_amount,
    compute_arithmetic_mean,
)


def filter_years(years: List[int], start: int, end: int) -> List[int]:
    """Return only those years that fall within [start, end] inclusive."""
    return [year for year in years if start <= year <= end]


def main():
    parser = argparse.ArgumentParser(description="Compute the average cash flow from 2011–2013.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # 1. Discover which years have cash‐flow information in the DB.
    all_years = get_available_years_for_metric("cash_flow")

    # 2. Keep only the years 2011, 2012 and 2013 (in case the DB grows later).
    target_years = filter_years(all_years, 2011, 2013)
    if len(target_years) < 3:
        raise ValueError("Database does not contain all required years (2011–2013) for cash_flow.")

    # 3. Retrieve the cash-flow amounts for each of those years.
    cash_flow_values = [get_metric_amount("cash_flow", yr) for yr in target_years]

    # 4. Compute the arithmetic mean using the helper tool.
    avg_cash_flow = compute_arithmetic_mean(cash_flow_values)

    # 5. Convert to an int because the expected answer is in whole millions.
    answer = int(round(avg_cash_flow))

    # 6. Persist the answer.
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()