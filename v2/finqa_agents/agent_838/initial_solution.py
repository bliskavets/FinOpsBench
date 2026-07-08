import argparse


def compute_citi_growth():
    """Compute overall percentage growth of Citi cumulative total return from 2010 to 2015."""
    # Hard-coded table extracted from scenario description
    table = [
        {"date": "31-dec-2010", "citi": 100.00},
        {"date": "30-dec-2011", "citi": 55.67},
        {"date": "31-dec-2012", "citi": 83.81},
        {"date": "31-dec-2013", "citi": 110.49},
        {"date": "31-dec-2014", "citi": 114.83},
        {"date": "31-dec-2015", "citi": 110.14},
    ]

    # Identify starting value for 2010 and ending value for 2015
    start_row = next(row for row in table if row["date"].endswith("2010"))
    end_row = next(row for row in table if row["date"].endswith("2015"))

    start_value = start_row["citi"]
    end_value = end_row["citi"]

    growth_percentage = (end_value - start_value) / start_value * 100

    # Round to 2 decimal places as shown in the sample answer
    return f"{growth_percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = compute_citi_growth()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()