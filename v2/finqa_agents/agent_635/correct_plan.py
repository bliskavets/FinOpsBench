import argparse
from tools import list_debt_maturity_years, get_debt_maturity_amount


def compute_five_year_sum(start_after_year: int = 2008) -> int:
    """Compute the sum of the annual long-term debt maturities for the first
    five calendar years strictly after *start_after_year* using the helper
    tools provided in tools.py.

    The question asks: "as of December 2008 what was the sum of the annual
    long-term debt maturities due in five years".  Hence we need the amounts
    for 2009-2013 inclusive (the first five years following 2008).
    """
    # Discover which years are present in the DB
    years_available = sorted(list_debt_maturity_years())

    # Select the first five years strictly greater than the reference year.
    target_years = [y for y in years_available if y > start_after_year][:5]

    # Defensive check: ensure we indeed got five distinct years.
    if len(target_years) != 5:
        raise RuntimeError(
            f"Expected 5 consecutive years after {start_after_year}, "
            f"found {len(target_years)} years: {target_years}"
        )

    # Fetch individual maturity amounts and accumulate.
    total = 0
    for yr in target_years:
        amt = get_debt_maturity_amount(yr)
        total += amt
    return total


def main():
    parser = argparse.ArgumentParser(description="Correct plan to answer the long-term debt question.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    answer_int = compute_five_year_sum()

    # Write the answer as a plain integer (already expressed in thousands, per source table)
    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()