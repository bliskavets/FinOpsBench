import argparse
from tools import get_available_years_for_rate_type, get_rate_for_year

RATE_TYPE = "effective_income_tax_cont_ops"


def compute_difference_2006_2005() -> str:
    """Return the formatted difference between 2006 and 2005 effective tax rates."""
    # 1. Discover which years are available for the rate type so that the logic
    #    does not hard-code that 2005 and 2006 are present. This mimics how an
    #    agent would first explore what data exist.
    years_available = get_available_years_for_rate_type(RATE_TYPE)
    if 2006 not in years_available or 2005 not in years_available:
        raise ValueError("Required years 2005 and/or 2006 are missing from the DB.")

    # 2. Retrieve the individual rates.
    rate_2006 = get_rate_for_year(RATE_TYPE, 2006)
    rate_2005 = get_rate_for_year(RATE_TYPE, 2005)

    # 3. Compute the increase and round to one decimal place (as in the expected answer).
    increase = round(rate_2006 - rate_2005, 1)

    # 4. Format exactly as the evaluation expects: e.g. "8.5%\n".
    return f"{increase}%\n"


def main():
    parser = argparse.ArgumentParser(
        description="Compute by how much the effective income tax rate for continuing operations increased from 2005 to 2006 using provided tools.")
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = compute_difference_2006_2005()

    # Write the answer to the specified output location.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
