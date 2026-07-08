import argparse
from typing import List

# Import the high-level helper functions (our "tools")
from tools import (
    get_years_with_hub_data,
    get_hub_trading_percentage,
    compute_average,
)


def solve_average_hub_trading(start_year: int, end_year: int) -> float:
    """High-level routine that follows these steps:

    1. Ask the DB which *years* in the requested interval actually have data.
    2. For every returned year, fetch the corresponding percentage.
    3. Compute the arithmetic mean rounded to one decimal place using the
       pre-defined helper `compute_average`.
    """

    # Step 1: discover available years in the range
    years: List[int] = get_years_with_hub_data(start_year, end_year)
    if not years:
        raise RuntimeError("No data found in the specified range.")

    # Step 2: gather the percentages year-by-year via the abstraction tool
    percentages: List[float] = [get_hub_trading_percentage(y) for y in years]

    # Step 3: compute the requested average
    return compute_average(percentages)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the average percent of trading through telecommunication hubs for 2008-2010."
    )
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Using the dedicated helper to solve the problem in a structured way
    average_pct: float = solve_average_hub_trading(2008, 2010)
    answer: str = f"{average_pct}"

    # Persist the result so the evaluation pipeline can read it later
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()