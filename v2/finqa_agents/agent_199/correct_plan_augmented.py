import argparse

from tools_augmented import (
    get_total_contractual_cash_obligations,
    get_contractual_cash_due_within_one_year,
    compute_percentage,
)


def main():
    """Deterministically compute the answer for the augmented environment.

    Steps
    -----
    1. Pick the fiscal year that the scenario text is talking about (2011).
    2. Query the aggregate contractual-cash-obligation *total* for that year.
    3. Query the portion of the same obligations maturing in <1 year.
    4. Convert the ratio to a human-readable percentage string.
    5. Persist the result to the requested output path.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    fiscal_year_of_interest = 2011  # derived from the scenario description

    # --- Fetch numerator and denominator via the tool abstraction.
    total_millions = get_total_contractual_cash_obligations(fiscal_year_of_interest)
    lt1yr_millions = get_contractual_cash_due_within_one_year(fiscal_year_of_interest)

    # --- Compute the percentage (rounded to nearest whole percent by default).
    answer = compute_percentage(lt1yr_millions, total_millions)

    # --- Persist answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
