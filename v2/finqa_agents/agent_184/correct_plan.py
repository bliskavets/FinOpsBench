import argparse

from tools import (
    get_cash_provided_by_operations_adjusted,
    get_receivables_securitization_amount,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1: Fetch the underlying numeric data for 2010 via the provided tools
    adjusted_ops_cash_2010 = get_cash_provided_by_operations_adjusted(2010)
    securitization_impact_2010 = get_receivables_securitization_amount(2010)

    # Step 2: Calculate the proportion (percentage) that the securitization amount
    # represents of the total adjusted cash provided by operations.
    percent = compute_percentage(
        part=securitization_impact_2010,
        whole=adjusted_ops_cash_2010,
        decimals=1,  # one-decimal precision as expected in the report
    )

    answer = f"{percent}%"

    # Step 3: Persist the answer for downstream evaluation
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
