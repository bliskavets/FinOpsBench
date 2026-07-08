import argparse
from tools import list_available_years, get_total_gain_loss_by_year

"""
This script represents the *reference* reasoning path an agent should be able
to reproduce with the provided tools in order to answer the business question:

    "By what amount is the total gains/(losses) on financial assets and
     financial liabilities at fair value at 2018 different from 2017?"

Steps (all achievable with the public tool API):
1. Ask the database which fiscal years are available (list_available_years).
2. Verify that both 2017 and 2018 are present. Those are the two consecutive
   years of interest.
3. Fetch the total gain/loss figure for each of those years
   (get_total_gain_loss_by_year).
4. Compute the arithmetic difference: 2018 total minus 2017 total.
5. Output that number as a plain string so that the grader can compare it to
   the ground-truth answer.

The internal synthetic database (built earlier) contains
  2017: +3,000 (millions)
  2018: –4,761 (millions)
Hence 2018 − 2017  =  −4,761 − 3,000  =  −7,761
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Discover which fiscal years exist in the dataset
    years = list_available_years()  # ascending order guaranteed by the tool

    # 2. Ensure required years are present
    required_years = {2017, 2018}
    if not required_years.issubset(years):
        raise ValueError("2017 and/or 2018 are missing from the database")

    # 3. Pull the gain/loss totals for each year
    total_2017 = get_total_gain_loss_by_year(2017)
    total_2018 = get_total_gain_loss_by_year(2018)

    # 4. Compute the difference (2018 minus 2017)
    difference = total_2018 - total_2017

    # 5. Persist result
    with open(args.output, "w") as f:
        f.write(str(difference))


if __name__ == "__main__":
    main()