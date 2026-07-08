import argparse

from tools import (
    get_total_future_minimum_lease_payments,
    get_amount_representing_interest,
)


def solve_question() -> str:
    """Compute the percentage of future minimum lease payments that
    corresponds to interest.

    Steps (all via the public tools):
        1. Retrieve the aggregate future minimum lease payments.
        2. Retrieve the portion that represents interest.
        3. Divide, convert to percentage, round to one decimal place.
    """
    total_payments_thousands = get_total_future_minimum_lease_payments()
    interest_thousands = get_amount_representing_interest()

    percentage = (interest_thousands / total_payments_thousands) * 100
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the portion of Entergy Louisiana's future minimum lease payments that will be used for interest payments.",
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer should be written.")
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
