import argparse

from tools import (
    fetch_acquisition_item_amount,
    calculate_percentage,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Compute goodwill as a percentage of net assets acquired")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Retrieve the individual monetary figures from the database
    # ------------------------------------------------------------------
    goodwill_amount = fetch_acquisition_item_amount("goodwill")
    net_assets_amount = fetch_acquisition_item_amount("net assets acquired")

    # ------------------------------------------------------------------
    # Step-2: Perform the percentage calculation (rounded to 1 decimal)
    # ------------------------------------------------------------------
    goodwill_pct = calculate_percentage(goodwill_amount, net_assets_amount, decimals=1)

    # ------------------------------------------------------------------
    # Step-3: Convert numeric percentage to human-readable form
    # ------------------------------------------------------------------
    answer_str = format_percentage(goodwill_pct)

    # ------------------------------------------------------------------
    # Step-4: Persist the answer so that the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()