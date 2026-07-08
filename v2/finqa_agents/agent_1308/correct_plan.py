import argparse

from tools import (
    list_years_with_item,
    get_financial_item_amount,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: Discover what fiscal years have working-capital data
    years_available = list_years_with_item("working capital")
    if 2012 not in years_available or 2011 not in years_available:
        raise RuntimeError("Required fiscal years 2011 and 2012 are not present in the DB.")

    # Step 2: Retrieve the actual working-capital figures (amounts are in millions)
    wc_2012 = get_financial_item_amount(2012, "working capital")
    wc_2011 = get_financial_item_amount(2011, "working capital")

    # Step 3: Calculate the percentage change from 2011 to 2012 and format it
    answer = calculate_percentage_change(wc_2012, wc_2011)

    # Step 4: Persist the answer so the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()