import argparse

# Import the abstractions defined for the initial environment
from tools import (
    get_contractual_obligation_amount,
    compute_percentage_part_of_total,
)


def main():
    parser = argparse.ArgumentParser(
        description="Derive the portion of total contractual obligations attributable to long-term debt."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the computed answer will be written",
    )
    args = parser.parse_args()

    # 1. Fetch the amount associated with long-term debt
    long_term_debt = get_contractual_obligation_amount("long-term debt")

    # 2. Fetch the aggregate total of all contractual obligations
    total_obligations = get_contractual_obligation_amount("total")

    # 3. Compute the percentage share and format it with one decimal place
    answer = compute_percentage_part_of_total(long_term_debt, total_obligations)

    # 4. Persist the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
