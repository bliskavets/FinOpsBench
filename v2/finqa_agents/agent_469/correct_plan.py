import argparse
from typing import Optional
from tools import (
    get_available_years,
    get_end_of_year_warranty_reserve,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in warranty reserve between 2009 and 2010 using provided tools."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # 1. Discover available years (not strictly needed for the math, but
    #    demonstrates multi-tool interaction and guards against missing data).
    years = get_available_years()
    if 2009 not in years or 2010 not in years:
        raise ValueError("Database does not contain the required fiscal years (2009 & 2010).")

    # 2. Fetch the year-end balances for both years.
    balance_2009: Optional[float] = get_end_of_year_warranty_reserve(2009)
    balance_2010: Optional[float] = get_end_of_year_warranty_reserve(2010)

    if balance_2009 is None or balance_2010 is None:
        raise ValueError("Unable to retrieve one of the balances from the database.")

    # 3. Compute percentage change using the dedicated tool.
    pct_change = calculate_percentage_change(balance_2009, balance_2010)

    # 4. Round to nearest whole percentage point (financial reports usually round).
    answer = f"{round(pct_change)}%"

    # 5. Persist answer to the designated output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()