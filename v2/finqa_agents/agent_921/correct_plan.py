import argparse
from pathlib import Path

# Import the high-level tools that abstract access to the synthetic database
from tools import (
    fetch_yearly_lease_payment,
    fetch_total_minimum_lease_payments,
)


def compute_percentage_for_2016() -> str:
    """Compute the percentage of total future minimum lease payments that is due in 2016.

    The calculation relies entirely on the two public tools exposed in
    tools.py, *without* any direct SQL or table knowledge:
        1. ``fetch_yearly_lease_payment`` – to obtain the 2016 cash flow.
        2. ``fetch_total_minimum_lease_payments`` – to obtain the denominator.

    The final answer is rounded to the nearest whole percent and returned as a
    string with a trailing percent sign (e.g., "11%"), matching the expected
    answer format.
    """
    payment_2016_thousands = fetch_yearly_lease_payment("2016")
    total_payments_thousands = fetch_total_minimum_lease_payments()

    raw_pct = (payment_2016_thousands / total_payments_thousands) * 100
    rounded_pct = round(raw_pct)

    return f"{rounded_pct}%"


def main():
    parser = argparse.ArgumentParser(
        description="Derive the answer for the synthetic-finance QA task and write it to a file."
    )
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = compute_percentage_for_2016()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
