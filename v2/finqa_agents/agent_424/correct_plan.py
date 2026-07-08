import argparse
from tools import list_years_in_range, get_earnings_for_year, compute_average_millions

def main():
    parser = argparse.ArgumentParser(description="Derive average undistributed earnings (2010–2012).")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    # 1. Identify the fiscal years we care about (inclusive).
    years = list_years_in_range(2010, 2012)

    # 2. Retrieve the earnings for each year via the dedicated tool.
    earnings_values = [get_earnings_for_year(yr) for yr in years]

    # 3. Compute the average using the helper tool that formats to one decimal.
    avg_earnings = compute_average_millions(earnings_values)

    answer = f"{avg_earnings:.1f}\n"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
