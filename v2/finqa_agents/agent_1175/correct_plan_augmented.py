import argparse
import math
from typing import List

# Import the higher-level tools that operate on the augmented DB
from tools_augmented import (
    list_business_units,
    get_unit_operating_profit,
    list_years_with_operating_profit,
    sum_numbers,
    average_numbers,
)


def round_half_up(x: float) -> int:
    """Round *x* to the nearest integer with halves rounded away from zero."""
    return int(math.floor(x + 0.5)) if x >= 0 else int(math.ceil(x - 0.5))


def compute_segment_operating_profit(segment: str, year: int) -> float:
    """Aggregate operating-profit across all business units of *segment* for *year*."""
    units: List[str] = list_business_units(segment)
    if not units:
        raise ValueError(f"Segment '{segment}' has no business units recorded.")

    profits: List[float] = [get_unit_operating_profit(u, year) for u in units]
    return sum_numbers(profits)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    segment = "Electronic Systems"

    # Step 1: discover relevant fiscal years (should include 2008-2010)
    years_available: List[int] = list_years_with_operating_profit(segment)
    target_years: List[int] = [y for y in years_available if 2008 <= y <= 2010]
    if len(target_years) != 3:
        raise RuntimeError("Database does not contain complete 2008–2010 data for the segment")

    # Step 2: compute segment-level operating profit for each year
    yearly_profits: List[float] = [compute_segment_operating_profit(segment, yr) for yr in target_years]

    # Step 3: average the three yearly numbers
    avg_profit: float = average_numbers(yearly_profits)

    # Step 4: round to the nearest whole million per expected answer format
    answer_int: int = round_half_up(avg_profit)

    # Persist answer
    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()
