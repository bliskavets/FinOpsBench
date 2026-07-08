import argparse
from tools import (
    get_sponsorship_amount_for_year,
    get_total_future_minimum_sponsorship_payments,
)


def calculate_percentage(numerator: int, denominator: int) -> str:
    """Return the whole-number percentage string, e.g. "12%"."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is zero.")
    pct = round(numerator / denominator * 100)
    return f"{pct}%"


def main(output_path: str):
    # 1. Retrieve the scheduled amount for 2018
    amount_2018 = get_sponsorship_amount_for_year("2018")

    # 2. Retrieve the total of all future minimum sponsorship payments
    total_future_min = get_total_future_minimum_sponsorship_payments()

    # 3. Calculate the percentage share of the 2018 amount
    answer = calculate_percentage(amount_2018, total_future_min)

    # 4. Persist the answer
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer to the sponsorship percentage question.")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()
    main(args.output)
