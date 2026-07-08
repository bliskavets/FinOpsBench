import argparse

from tools import (
    get_sponsorship_payment_for_year,
    get_total_future_min_sponsorship_payments,
    calculate_percentage,
)


def solve_question() -> str:
    """Implements the step-by-step reasoning to answer the question.

    Question (paraphrased):
        As of Dec 31 2012, what percentage do the 2012 minimum sponsorship &
        marketing payments represent relative to the *total* future minimum
        payments?

    High-level plan:
        1. Retrieve the 2012 commitment figure (in thousands of USD).
        2. Retrieve the total of all future commitments (same units).
        3. Compute (2012 / total) * 100, rounded to 1 decimal place and add
           a percent sign.
    """
    amount_2012 = get_sponsorship_payment_for_year("2012")
    total_future = get_total_future_min_sponsorship_payments()

    # Convert to percentage string like "31.2%" (one decimal place)
    percent_str = calculate_percentage(amount_2012, total_future, decimal_places=1)
    return percent_str


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that answers the sponsorship percentage question using tools."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written."
    )
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()