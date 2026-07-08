import argparse
from tools import fetch_payment_amount, compute_percentage_decrease


CATEGORY = "deferred acquisition payments"
YEAR_FORMER = "2011"
YEAR_LATER = "2012"


def main(output_path: str):
    """Obtain the required yearly figures via tools and compute the percentage decrease.

    The logic mirrors the manual calculation but is executed exclusively through the
    abstractions exposed in tools.py so that an agent could replicate the steps.
    """

    # Step 1 – retrieve the two relevant amounts
    former_value = fetch_payment_amount(CATEGORY, YEAR_FORMER)  # 2011 figure
    later_value = fetch_payment_amount(CATEGORY, YEAR_LATER)    # 2012 figure

    # Step 2 – calculate the percentage decrease
    pct_decrease = compute_percentage_decrease(former_value, later_value)

    # Step 3 – format the answer as a percentage string with two decimals
    answer_str = f"{pct_decrease:.2f}%"

    # Persist the result so the evaluation harness can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve the contingent acquisition payment question.")
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written.")
    args = parser.parse_args()

    main(args.output)