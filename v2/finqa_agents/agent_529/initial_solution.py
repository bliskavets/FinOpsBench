import argparse
import json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # The table extracted from the scenario description
    # date format : value pairs for Citi and S&P 500 cumulative total return index (base 100 at 31-Dec-2010)
    table = [
        {"date": "31-dec-2010", "citi": 100.00, "sp500": 100.00},
        {"date": "30-dec-2011", "citi": 55.67, "sp500": 102.11},
        {"date": "31-dec-2012", "citi": 83.81, "sp500": 118.45},
        {"date": "31-dec-2013", "citi": 110.49, "sp500": 156.82},
        {"date": "31-dec-2014", "citi": 114.83, "sp500": 178.28},
        {"date": "31-dec-2015", "citi": 110.14, "sp500": 180.75},
    ]

    # Helper to fetch row by date suffix year 2010/2013 etc.
    def get_row_by_year(year):
        for row in table:
            if row["date"].endswith(str(year)):
                return row
        raise ValueError(f"Year {year} not found in table")

    # Baseline (2010) values
    base_row = get_row_by_year(2010)
    citi_base = base_row["citi"]
    sp_base = base_row["sp500"]

    # Year of interest (2013) values
    year_row = get_row_by_year(2013)
    citi_2013 = year_row["citi"]
    sp_2013 = year_row["sp500"]

    # Growth since baseline
    citi_growth = citi_2013 - citi_base
    sp_growth = sp_2013 - sp_base

    if sp_growth == 0:
        raise ZeroDivisionError("S&P 500 growth is zero, ratio undefined")

    ratio = citi_growth / sp_growth

    # The expected format appears to keep three decimal places (e.g., .185)
    answer = f"{ratio:.3f}".lstrip('0')  # remove leading 0 to match ".185" style

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()