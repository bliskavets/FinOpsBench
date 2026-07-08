import argparse

from tools import (
    list_available_operating_profit_years,
    get_aeronautics_operating_profit,
    calculate_growth_rate,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1) Discover which years are available in the database.
    years = list_available_operating_profit_years()

    # 2) We need the growth from 2010 -> 2011 (question explicitly says 2011 growth).
    if 2010 not in years or 2011 not in years:
        raise RuntimeError("Required years 2010 and 2011 are missing from the dataset")

    profit_2010 = get_aeronautics_operating_profit(2010)
    profit_2011 = get_aeronautics_operating_profit(2011)

    # 3) Compute growth rate.
    growth_rate = calculate_growth_rate(profit_2010, profit_2011)

    # 4) Format answer with one decimal place followed by the percent sign.
    answer = f"{growth_rate}%"

    # 5) Persist answer.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
