import argparse

# Import the tools that provide controlled access to the synthetic DB
from tools import (
    get_goodwill_amount,
    get_total_goodwill,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve the goodwill allocated to the Market Making reporting unit for 2012.
    market_making_goodwill_2012 = get_goodwill_amount("Market Making", 2012)

    # Step 2: Retrieve the total goodwill for 2012 (all reporting units combined).
    total_goodwill_2012 = get_total_goodwill(2012)

    # Step 3: Compute the percentage share of Market Making in the total.
    percentage_str = calculate_percentage(market_making_goodwill_2012, total_goodwill_2012)

    # Step 4: Persist the answer so that the evaluation script can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percentage_str)


if __name__ == "__main__":
    main()
