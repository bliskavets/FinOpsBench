import argparse
from tools import (
    list_payment_years,
    get_amount_for_year,
    get_total_future_minimum_lease_payments,
)

def main():
    parser = argparse.ArgumentParser(description="Compute portion of lease payments due within next 12 months.")
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    # 1. Identify the closest upcoming payment year (earliest calendar year listed).
    years = list_payment_years()
    if not years:
        raise RuntimeError("No year-specific lease payment rows found in database.")
    next_year = min(years)

    # 2. Fetch the payment amount scheduled for that year.
    payment_next_year = get_amount_for_year(next_year)

    # 3. Fetch the total future minimum lease payments.
    total_future_payments = get_total_future_minimum_lease_payments()

    # 4. Compute the percentage representing the portion due within 12 months.
    portion_percentage = payment_next_year / total_future_payments * 100
    answer = f"{portion_percentage:.1f}%"

    # 5. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
