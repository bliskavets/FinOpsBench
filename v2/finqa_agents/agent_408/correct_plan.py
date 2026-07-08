import argparse
from tools import (
    get_total_debt_2013,
    get_total_debt_2014,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in total debt from 2013 to 2014")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: Retrieve the necessary data via the provided tools
    debt_2013 = get_total_debt_2013()
    debt_2014 = get_total_debt_2014()

    if debt_2013 is None or debt_2014 is None:
        raise RuntimeError("Could not fetch required debt figures from the database.")

    # Step 2: Calculate the percentage change using the helper tool
    pct_change = calculate_percentage_change(debt_2013, debt_2014)

    # Step 3: Format the result to one decimal place followed by a percent sign
    answer = f"{pct_change:.1f}%"

    # Step 4: Persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
