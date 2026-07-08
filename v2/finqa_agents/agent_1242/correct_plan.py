import argparse
from tools import (
    list_future_sponsorship_buckets,
    get_future_sponsorship_amount,
    get_total_future_minimum_payments,
)

"""
correct_plan.py
================
This script demonstrates the *exact* chain-of-thought an agent is expected to
re-discover with the help of the public tools.

Plan in words (multi-hop):
1. Ask the database which time buckets are disclosed.
2. From that list, determine the earliest three *individual* calendar-year
   buckets – these represent the “next three years”.  (Ignore any bucket that
   is not a pure year such as “2022 and thereafter”.)
3. For each of those three buckets, retrieve the monetary amount.
4. Sum the three amounts.
5. Retrieve the grand total of future minimum sponsorship & other payments.
6. Compute the portion that the next-three-years amount represents of the total
   and express it as a percentage rounded to one decimal place.
7. Output the result as a string (e.g., "35.9%").

NOTE:  All amounts in the database are stored in thousands of USD, but because
both numerator and denominator use the same unit, the units cancel out – no
conversion is needed.
"""


def compute_percentage_next_three_years() -> str:
    # Step 1 – discover available buckets
    buckets = list_future_sponsorship_buckets()

    # Step 2 – filter to buckets that are *exact* 4-digit years and sort them
    numeric_years = sorted(
        int(b) for b in buckets if b.isdigit() and len(b) == 4
    )
    if len(numeric_years) < 3:
        raise RuntimeError("Database does not contain at least three yearly buckets")

    next_three_years = numeric_years[:3]  # earliest three years chronologically

    # Step 3 & 4 – sum their amounts
    amount_next_three_years = 0
    for year in next_three_years:
        amt = get_future_sponsorship_amount(str(year))
        amount_next_three_years += amt

    # Step 5 – total future minimum payments
    total_amount = get_total_future_minimum_payments()

    # Step 6 – compute percentage (rounded to one decimal place)
    percentage = round((amount_next_three_years / total_amount) * 100, 1)
    return f"{percentage}%"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = compute_percentage_next_three_years()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
