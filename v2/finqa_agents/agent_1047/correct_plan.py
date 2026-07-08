import argparse
from tools import (
    list_company_fiscal_years,
    get_company_cumulative_value,
    compute_percentage_change,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    company_name = "apple inc."

    # 1. Discover which fiscal-year datapoints exist for Apple Inc.
    years = list_company_fiscal_years(company_name)
    if len(years) < 2:
        raise RuntimeError("Not enough yearly datapoints to compute a multi-year return.")

    # 2. Identify the first and last fiscal years in the sequence
    start_year = years[0]
    end_year = years[-1]

    # 3. Retrieve cumulative $100-investment values for those years
    start_value = get_company_cumulative_value(company_name, start_year)
    end_value = get_company_cumulative_value(company_name, end_year)

    # 4. Compute total shareholder return over the full horizon
    return_percent = compute_percentage_change(start_value, end_value)

    answer = f"{int(return_percent)}%"  # cast to int to drop the .0, matches formatting e.g. "331%"

    # 5. Persist answer
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()