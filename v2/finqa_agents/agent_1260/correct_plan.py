import argparse
from typing import List

# Import the tools that abstract every interaction with the database or numeric logic
from tools import (
    list_dva_sensitivity_years,
    get_dva_sensitivity_value,
    compute_percentage_change,
)


def _find_closest_consecutive_years(years: List[int]) -> tuple[int, int]:
    """Utility that, given an ordered list of integers, finds the two
    chronologically-closest consecutive years. For a list like
    [2010, 2011, 2012] the function returns (2011, 2012).

    In our tiny DB this will return (2011, 2012) but the logic is generic
    enough to work for a larger series without hard-coding the years.
    """
    if len(years) < 2:
        raise ValueError("Need at least two years to compute year-over-year change.")

    # The list is already sorted (guaranteed by the tool), so take the last two
    return years[-2], years[-1]


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the year-over-year percentage change in the one-basis-point "
            "DVA sensitivity for JPMorgan Chase between the last two available years."
        )
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: discover which years are present in the DB
    # ------------------------------------------------------------------
    available_years = list_dva_sensitivity_years()

    # Step 2: pick the latest two consecutive years (generic logic)
    year_prev, year_curr = _find_closest_consecutive_years(available_years)

    # Step 3: fetch the sensitivity values for those two years
    value_prev = get_dva_sensitivity_value(year_prev)
    value_curr = get_dva_sensitivity_value(year_curr)

    # Step 4: compute percentage change (curr vs prev)
    answer = compute_percentage_change(value_prev, value_curr)

    # Step 5: write the result to disk
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
