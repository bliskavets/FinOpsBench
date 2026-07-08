import argparse
from statistics import mean

from tools import get_provisions_for_year_range

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # We need the net provision figures for the fiscal years 2015–2017 (inclusive).
    start_year, end_year = 2015, 2017
    provisions_dict = get_provisions_for_year_range(start_year, end_year)

    if len(provisions_dict) != (end_year - start_year + 1):
        missing = {y for y in range(start_year, end_year + 1)}.difference(provisions_dict)
        raise ValueError(f"Database is missing provision data for years: {sorted(missing)}")

    # Compute the average and round to one decimal place, as required by the expected answer format.
    avg_provision = round(mean(provisions_dict.values()), 1)

    with open(args.output, "w") as f:
        f.write(str(avg_provision))

if __name__ == "__main__":
    main()