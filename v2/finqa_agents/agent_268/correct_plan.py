import argparse

from tools import (
    get_transaction_revenues,
    get_total_net_revenues,
    calculate_percentage,
)


def main(output_path: str):
    """Derive the required percentage by orchestrating the available tools.

    The workflow intentionally performs the computation in multiple steps to
    mimic how an agent would chain tool calls:
    1. Fetch the 2012 transaction revenues for the Investment Management segment.
    2. Fetch the 2012 total net revenues for the same segment.
    3. Calculate the percentage of the first over the second.
    4. Persist the answer to ``output_path``.
    """

    segment = "Investment Management"
    year = 2012

    # Step 1: obtain numerator
    transaction_rev = get_transaction_revenues(segment, year)

    # Step 2: obtain denominator
    total_net_rev = get_total_net_revenues(segment, year)

    # Step 3: compute percentage using the helper tool
    answer = calculate_percentage(transaction_rev, total_net_rev)

    # Step 4: write the answer to the requested file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan for Investment Management percentage question.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    main(args.output)
