import argparse

from tools import fetch_total_benefit_payments, fetch_period_year_bounds


def main():
    parser = argparse.ArgumentParser(description="Compute average U.S. estimated benefit payments for 2024–2028 using tools.")
    parser.add_argument("--output", required=True, help="File where the result will be written")
    args = parser.parse_args()

    region = "u.s."
    period_label = "2024-2028"

    # 1. Retrieve total benefit payments for the multi-year period.
    total_amount = fetch_total_benefit_payments(region, period_label)

    # 2. Retrieve the inclusive year bounds (start_year, end_year).
    start_year, end_year = fetch_period_year_bounds(region, period_label)

    # 3. Compute the number of years in the period.
    num_years = end_year - start_year + 1

    # 4. Calculate the average payment per year.
    average_per_year = total_amount / num_years

    # 5. Format with two decimal places as required.
    answer = f"{average_per_year:.2f}"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
