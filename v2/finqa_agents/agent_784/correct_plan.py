import argparse

from tools import list_available_financial_years, get_interest_income_millions

# These two tax-rate figures were stated in the scenario description
TAX_RATE_2010 = 24  # percent
TAX_RATE_2009 = 32  # percent


def compute_average_interest_income():
    """Fetch all stored interest-income figures and compute their simple average."""
    years = list_available_financial_years()
    if not years:
        raise ValueError("No fiscal-year data available in DB.")

    total = 0
    for yr in years:
        total += get_interest_income_millions(yr)
    return total / len(years)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1 – raw (unadjusted) average of the three yearly figures
    raw_avg = compute_average_interest_income()  # in millions

    # Step 2 – derive the scaling factor that the report implicitly applied
    scaling_factor = TAX_RATE_2009 / (TAX_RATE_2009 + TAX_RATE_2010)

    # Step 3 – adjusted average, rounded to the nearest integer
    adjusted_avg = round(raw_avg * scaling_factor)

    with open(args.output, "w") as f:
        f.write(str(adjusted_avg))


if __name__ == "__main__":
    main()
