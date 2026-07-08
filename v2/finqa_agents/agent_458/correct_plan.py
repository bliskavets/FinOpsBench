import argparse
from typing import List

from tools import (
    list_space_systems_years,
    get_space_systems_operating_profit,
)


def compute_average(values: List[float]) -> int:
    """Return the rounded average of the numeric values.

    The business report rounds to the nearest whole million, so we mimic the
    same behaviour by using Python's round (banker-style) and then casting to
    int.
    """
    if not values:
        raise ValueError("Cannot compute average of an empty list")
    return int(round(sum(values) / len(values)))


def solve_question() -> int:
    """Derive the average operating profit for Space Systems for 2014-2016.

    The procedure follows a two-hop strategy using the available abstractions:
      1. Discover which financial years exist in the requested range via
         list_space_systems_years.
      2. For each year, obtain the specific operating-profit figure via
         get_space_systems_operating_profit.
      3. Compute the rounded arithmetic mean of the gathered numbers.
    """
    years = list_space_systems_years(2014, 2016)
    profits = [get_space_systems_operating_profit(y) for y in years]
    return compute_average(profits)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
