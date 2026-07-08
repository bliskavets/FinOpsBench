import argparse

from tools import get_cash_payment_for_year, get_years_with_cash_payment_between


def compute_difference(start_year: int, end_year: int) -> int:
    """Compute the difference in cash payments between *end_year* and *start_year*.

    A positive result means payments increased; a negative result means they
    decreased.
    """
    # 1. Verify that we actually have data for both years (defensive programming).
    available_years = set(get_years_with_cash_payment_between(start_year, end_year))
    if start_year not in available_years or end_year not in available_years:
        raise ValueError("Required years are missing from the database.")

    # 2. Retrieve the concrete payment figures (in millions) via the dedicated tool.
    payment_start = get_cash_payment_for_year(start_year)
    payment_end = get_cash_payment_for_year(end_year)

    # 3. Compute the difference as requested in the question statement.
    return payment_end - payment_start


def main():
    parser = argparse.ArgumentParser(description="Compute the PMI cash-payment difference between 2014 and 2015.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    difference = compute_difference(2014, 2015)

    # The grading harness expects the answer as a *plain string* in the output file.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()
