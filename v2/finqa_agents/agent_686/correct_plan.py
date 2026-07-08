import argparse

from tools import (
    retrieve_goodwill_amount,
    retrieve_total_purchase_allocation,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of goodwill to total purchase allocation using tools."
    )
    parser.add_argument("--output", required=True, help="File where answer will be written.")
    args = parser.parse_args()

    # Step 1: retrieve the individual amounts via abstracted tools
    goodwill_amt = retrieve_goodwill_amount()  # in thousands of dollars
    total_allocation_amt = retrieve_total_purchase_allocation()  # in thousands of dollars

    # Step 2: calculate the percentage using the helper tool
    answer_str = calculate_percentage(goodwill_amt, total_allocation_amt, round_to_int=True)

    # Step 3: persist the result
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
