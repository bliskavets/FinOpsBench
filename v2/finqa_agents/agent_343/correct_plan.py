import argparse
from tools import (
    get_years_with_volatility_data,
    get_expected_volatility,
    calculate_range,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # 1. Discover which fiscal years have volatility data.
    years = get_years_with_volatility_data()  # e.g., [2007, 2008, 2009]

    # 2. Retrieve the expected volatility for each of those years.
    volatilities = [get_expected_volatility(year) for year in years]

    # 3. Compute the numerical range (max – min).
    rng = calculate_range(volatilities)

    # 4. Format the answer to one decimal place, matching the style in the report.
    answer = f"{rng:.1f}"

    # 5. Persist the answer.
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()