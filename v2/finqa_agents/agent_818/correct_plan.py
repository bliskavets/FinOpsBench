import argparse
from typing import List

# Import the high-level helper functions ("tools") that provide controlled
# access to the synthetic database and a generic averaging helper.
from tools import (
    list_years_with_shift,
    get_cost_increase_millions,
    calculate_average,
)


def build_solution(bp_shift: int = 100) -> float:
    """Core deterministic logic for the task.

    1. Discover for which fiscal years we have sensitivity data for the
       requested parallel shift (100 bp).
    2. For each of those years retrieve the projected increase in annual
       interest cost (in millions of USD).
    3. Compute and return the arithmetic mean across the years.
    """
    years: List[int] = list_years_with_shift(bp_shift=bp_shift)
    if not years:
        raise RuntimeError("No sensitivity data found – DB population step must have failed.")

    # Collect the individual cost-increase figures
    increases: List[float] = [get_cost_increase_millions(year, bp_shift) for year in years]

    # Derive the average (still expressed in millions)
    return calculate_average(increases)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average increase in annual interest cost and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the output file to write the answer.")
    args = parser.parse_args()

    # Execute the deterministic plan
    average_millions: float = build_solution()

    # The expected answer format is a single number with one decimal place, e.g. "11.6".
    answer_str = f"{average_millions:.1f}"

    # Persist to the requested output file
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
