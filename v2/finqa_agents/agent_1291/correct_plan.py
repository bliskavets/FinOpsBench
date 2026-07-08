import argparse
from tools import get_years_for_company, get_cumulative_total_value

def compute_average_uncompounded(final_value: float, num_years: int) -> float:
    """Simple (un-compounded) average annual return given an ending cumulative
    value that started at 100.  For example, if the ending value is 189.57 and
    the horizon is 5 years, the average un-compounded return is 189.57 / 5 =
    37.914%."""
    return final_value / num_years


def format_percentage(value: float, precision: int = 1) -> str:
    """Format a float as a percentage string with the desired precision."""
    rounded = round(value, precision)
    return f"{rounded:.{precision}f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute JPMorgan Chase average uncompounded annual return by using tools.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    company = "jpmorgan chase"

    # 1. Discover what years are available for JPMorgan in the database.
    years = get_years_for_company(company)
    if not years:
        raise ValueError("No year data found for the specified company.")

    # 2. Identify the investment horizon (difference between first and last year).
    start_year, end_year = years[0], years[-1]
    num_years = end_year - start_year  # e.g. 2018 - 2013 = 5 years
    if num_years <= 0:
        raise ValueError("Need at least one year gap to compute returns.")

    # 3. Retrieve the cumulative ending value for the last year.
    ending_value = get_cumulative_total_value(company, end_year)

    # 4. Compute the average uncompounded annual return.
    avg_return_pct = compute_average_uncompounded(ending_value, num_years)

    # 5. Format the result as a percentage with one decimal place.
    answer_str = format_percentage(avg_return_pct, 1)

    # 6. Persist the answer.
    with open(args.output, 'w') as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
