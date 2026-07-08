import argparse
from tools import (
    get_index_value_on_date,
    calculate_return_percentage,
    calculate_profit_from_investment,
    round_to_nearest_ten_thousand,
)


INDEX_NAME = "NASDAQ Composite"
START_DATE = "2009-01-03"  # investment date
END_DATE = "2010-01-02"    # liquidation date
PRINCIPAL = 1_000_000        # $1,000,000 invested


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Fetch index values at the start and end dates.
    initial_value = get_index_value_on_date(INDEX_NAME, START_DATE)
    final_value = get_index_value_on_date(INDEX_NAME, END_DATE)

    # 2. Compute the cumulative return percentage.
    return_pct = calculate_return_percentage(initial_value, final_value)

    # 3. Translate percentage return into dollar profit.
    profit = calculate_profit_from_investment(PRINCIPAL, return_pct)

    # 4. Apply the rounding convention used in the report.
    rounded_profit = round_to_nearest_ten_thousand(profit)

    # 5. Persist the answer.
    with open(args.output, "w") as f:
        f.write(str(rounded_profit))


if __name__ == "__main__":
    main()
