import argparse
from tools_augmented import (
    list_company_fiscal_years,
    get_cumulative_value,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    company_name = "apple inc."

    # We know the 6-year period in question is FY-end 2008 → FY-end 2013.
    start_year = 2008
    end_year = 2013

    # Sanity-check that the database actually contains data points for those
    # fiscal years (raises if missing so that a failure is explicit).
    available_years = list_company_fiscal_years(company_name)
    if start_year not in available_years or end_year not in available_years:
        raise RuntimeError(
            f"Missing cumulative-return figures for {company_name} in either {start_year} or {end_year}."
        )

    # Fetch the cumulative $100-investment values at the start and end year.
    start_value = get_cumulative_value(company_name, start_year)
    end_value = get_cumulative_value(company_name, end_year)

    # Compute the total shareholder return over the six-year horizon.
    return_percent = compute_percentage_change(start_value, end_value)

    answer = f"{int(return_percent)}%"  # e.g. "331%"

    # Persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
