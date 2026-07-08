import argparse
from tools import (
    get_funds_deposited_in_insurance_trusts,
    get_total_restricted_cash,
    calculate_percentage,
)


def main():
    """Derive the required percentage of restricted cash held in insurance trusts.

    Steps (multi-hop):
        1. Retrieve the amount tied up in insurance trusts for 2006-07-01.
        2. Retrieve the total restricted cash balance for the same date.
        3. Compute the percentage using calculate_percentage helper.
    """

    target_date = "2006-07-01"  # ISO format matching the DB rows

    # Hop 1: specific component value
    insurance_trust_amount = get_funds_deposited_in_insurance_trusts(target_date)

    # Hop 2: overall denominator
    total_restricted_cash = get_total_restricted_cash(target_date)

    # Hop 3: derive final answer string
    answer_str = calculate_percentage(insurance_trust_amount, total_restricted_cash, rounding="round")

    # CLI output handling
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()