import argparse
from tools_augmented import (
    list_fiscal_years_with_parameter,
    get_parameter_value_for_year_revision,
    compute_range,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1: Discover all fiscal years that have any expected-volatility data
    all_years = list_fiscal_years_with_parameter("expected volatility")  # e.g. [2007 … 2012]

    # The report question refers to the *three-year* period used in the Black-Scholes
    # disclosure, which is FY2007-FY2009 (inclusive).  We therefore restrict the list
    # to those three earliest years.
    target_years = [yr for yr in all_years if yr in (2007, 2008, 2009)]

    # Sanity check – ensure we indeed obtained the three distinct years required
    if sorted(target_years) != [2007, 2008, 2009]:
        raise ValueError("Expected volatility data for 2007-2009 not found in DB")

    # Step 2: Retrieve the *latest* revision value for each of the three years
    vol_values = [
        get_parameter_value_for_year_revision(yr, "expected volatility") for yr in target_years
    ]

    # Step 3: Compute numerical range (max – min)
    rng = compute_range(vol_values)

    # Step 4: Format answer with one decimal place
    answer = f"{rng:.1f}"

    # Step 5: Persist
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()