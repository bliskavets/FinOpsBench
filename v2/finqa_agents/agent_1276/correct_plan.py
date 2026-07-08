import argparse
from tools import (
    get_principal_paid_million,
    get_outstanding_borrowings_billion,
    convert_million_to_dollars,
    convert_billion_to_dollars,
    calculate_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve raw figures (different units) via tools
    principal_paid_million = get_principal_paid_million(2015)  # returns 500.0
    outstanding_borrowings_billion = get_outstanding_borrowings_billion(2015)  # returns 2.5

    # Step 2: Convert both figures to the same base unit (dollars) using dedicated converters
    principal_paid_dollars = convert_million_to_dollars(principal_paid_million)
    outstanding_borrowings_dollars = convert_billion_to_dollars(outstanding_borrowings_billion)

    # Step 3: Compute the percentage relationship
    answer = calculate_percentage(principal_paid_dollars, outstanding_borrowings_dollars)

    # Step 4: Persist the result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()