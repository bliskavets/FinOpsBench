import argparse
from typing import List
from tools import list_years, get_operating_profit, compute_average

SEGMENT_NAME = "Space Systems"
START_YEAR = 2004
END_YEAR = 2006

def main(output_path: str) -> None:
    # 1. Enumerate the years of interest (inclusive)
    years: List[int] = list_years(START_YEAR, END_YEAR)

    # 2. Collect operating-profit numbers for every year
    profits: List[int] = [get_operating_profit(SEGMENT_NAME, yr) for yr in years]

    # 3. Compute the arithmetic mean
    average_raw: float = compute_average(profits)

    # 4. Round to the nearest whole million
    average_rounded: int = int(round(average_raw))

    with open(output_path, "w") as fh:
        fh.write(str(average_rounded))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan: average operating profit for Space Systems 2004-2006.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)