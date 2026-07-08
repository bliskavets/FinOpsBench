import argparse

# Import the abstractions (public tools) that were created in tools.py
from tools import (
    fetch_asset_amount,
    difference_in_amounts,
    format_as_decimal_string,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the numbers we need from the synthetic database.
    # ------------------------------------------------------------------
    amount_2008 = fetch_asset_amount("available-for-sale securities", 2008)
    amount_2007 = fetch_asset_amount("available-for-sale securities", 2007)

    # ------------------------------------------------------------------
    # Step-2: Compute the year-over-year change (2008 – 2007).
    # ------------------------------------------------------------------
    change = difference_in_amounts(amount_2008, amount_2007)

    # ------------------------------------------------------------------
    # Step-3: Format the answer to match the report style (e.g. "-.1").
    # ------------------------------------------------------------------
    answer_str = format_as_decimal_string(change)

    # ------------------------------------------------------------------
    # Step-4: Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
