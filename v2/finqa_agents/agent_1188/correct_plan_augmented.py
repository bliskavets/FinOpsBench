import argparse

from tools_augmented import (
    get_index_id_by_name,
    get_annual_closing_value,
    calculate_percentage_change,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute growth rate of S&P 500 index from 2011 to 2016 using augmented tools.",
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # --- Step 1: Resolve the internal database ID for the S&P 500 index ---
    sp500_id = get_index_id_by_name("S&P 500")

    # --- Step 2: Fetch the rebased annual closing values for the start and end years ---
    start_year, end_year = 2011, 2016
    start_value = get_annual_closing_value(sp500_id, start_year)
    end_value = get_annual_closing_value(sp500_id, end_year)

    # --- Step 3: Calculate the percentage change across the interval ---
    growth_pct = calculate_percentage_change(start_value, end_value)

    # --- Step 4: Nicely format the result (single-decimal percentage string) ---
    answer = format_percentage(growth_pct, decimals=1)

    # --- Step 5: Persist the answer so the test harness can read it ---
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
