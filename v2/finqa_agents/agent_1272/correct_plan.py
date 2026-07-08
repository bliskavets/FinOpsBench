import argparse
from tools import get_future_payment_amount, get_total_future_minimum_lease_payments


def compute_percentage(numerator: float, denominator: float) -> str:
    """Return the rounded whole-number percentage string, e.g. "11%"."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero, cannot compute percentage.")
    pct = round((numerator / denominator) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate percent of future minimum lease payments due in 2019")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step 1: fetch individual amounts via the provided tools
    amount_2019 = get_future_payment_amount("2019")
    total_payments = get_total_future_minimum_lease_payments()

    # Step 2: compute percentage
    answer = compute_percentage(amount_2019, total_payments)

    # Step 3: persist
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()