import argparse

from tools import (
    get_total_contractual_cash_obligations,
    get_contractual_cash_due_within_one_year,
    compute_percentage,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1 – obtain the denominator (total contractual cash obligations).
    total_obligations_millions = get_total_contractual_cash_obligations()

    # Step 2 – obtain the numerator (amount maturing in <1 year).
    due_within_one_year_millions = get_contractual_cash_due_within_one_year()

    # Step 3 – convert the ratio into a human-readable percentage string.
    answer = compute_percentage(due_within_one_year_millions, total_obligations_millions)

    # Persist the result.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
