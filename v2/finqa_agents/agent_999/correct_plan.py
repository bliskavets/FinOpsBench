import argparse

from tools import (
    get_outstanding_securities_for_plan,
    get_remaining_securities_for_plan,
    compute_percentage,
)


APPROVED_CATEGORY_NAME = "equity compensation plans approved by security holders"


def main():
    parser = argparse.ArgumentParser(description="Compute the portion of the approved equity compensation plan that remains available for future issuance.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve the relevant numeric facts from the database via the provided tools.
    outstanding = get_outstanding_securities_for_plan(APPROVED_CATEGORY_NAME)
    remaining = get_remaining_securities_for_plan(APPROVED_CATEGORY_NAME)

    # Step 2: Compute the percentage representing the portion still available.
    total = outstanding + remaining
    answer = compute_percentage(remaining, total, decimals=1)

    # Step 3: Persist the answer for the evaluation harness.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()