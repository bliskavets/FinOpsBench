import argparse

def compute_difference():
    """Compute difference in percentage cumulative total shareholder return between UPS and S&P 500 for 5-year period ending 12/31/2016."""
    # Values from the table (cumulative value of $100 invested on 12/31/2011)
    data = {
        "united parcel service inc.": 189.72,
        "standard & poor's 500 index": 198.09,
    }

    base_investment = 100.0  # starting point for all series

    # Calculate cumulative total return percentages for each series
    ups_return_pct = data["united parcel service inc."] - base_investment  # 89.72
    sp500_return_pct = data["standard & poor's 500 index"] - base_investment  # 98.09

    # Difference in percentage points (UPS – S&P 500)
    difference_pct_points = ups_return_pct - sp500_return_pct  # -8.37

    # Format the result to two decimal places with a percent sign
    return f"{difference_pct_points:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Initial solution to compute the required financial metric.")
    parser.add_argument("--output", type=str, required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer = compute_difference()

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
