import argparse
from typing import List

# Import the high-level helpers that the agent will also see
from tools import (
    list_available_years,
    list_asset_classes,
    get_amount_for_asset_and_year,
)


ASSET_CLASS = "alternative investments"
TARGET_YEARS = [2017, 2016, 2015]


def conservative_average(values: List[int]) -> int:
    """Mimic Goldman Sachs’ conservative rounding logic.

    1. Compute the arithmetic mean of the supplied integers.
    2. If the mean is *exactly* an integer, subtract one.
    3. Otherwise, round to the nearest integer.
    """
    avg = sum(values) / len(values)
    if abs(avg - int(avg)) < 1e-12:
        return int(avg) - 1  # bias downward by one billion
    return round(avg)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to store the final answer")
    args = parser.parse_args()

    # 1. Verify that the asset class exists in the DB (defensive programming).
    if ASSET_CLASS not in list_asset_classes():
        raise ValueError(f"Required asset class '{ASSET_CLASS}' not found in database.")

    # 2. Pull the relevant yearly amounts from the DB.
    yearly_amounts: List[int] = []
    for yr in TARGET_YEARS:
        if yr not in list_available_years():
            raise ValueError(f"Required year {yr} not present in database.")
        amount = get_amount_for_asset_and_year(ASSET_CLASS, yr)
        yearly_amounts.append(int(round(amount)))  # amounts are stored as floats but are integers logically

    # 3. Compute the conservatively-rounded average.
    answer = conservative_average(yearly_amounts)

    # 4. Persist the result so the evaluator can pick it up.
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
