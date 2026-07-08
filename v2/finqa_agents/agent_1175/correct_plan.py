import argparse
import math
from typing import List

# Import tools from the previously created tools.py
from tools import (
    list_years_with_metric,
    get_metric_value,
    compute_average,
)

def round_half_up(value: float) -> int:
    """Round *value* to the nearest integer; halves are rounded up (away from zero)."""
    return int(math.floor(value + 0.5)) if value >= 0 else int(math.ceil(value - 0.5))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    segment = "Electronic Systems"
    metric = "operating_profit"

    # 1. Discover which fiscal years have operating profit data for the segment
    all_years: List[int] = list_years_with_metric(segment, metric)

    # 2. We only care about the 2008–2010 window specified in the question.
    target_years = [y for y in all_years if 2008 <= y <= 2010]
    if len(target_years) < 3:
        raise ValueError("Database does not contain all required years (2008–2010)")

    # 3. Retrieve the operating profit values (in millions) for each year
    profits = [get_metric_value(segment, metric, year) for year in target_years]

    # 4. Compute the average of the three yearly profits
    average_profit = compute_average(profits)

    # 5. Round the average to the nearest whole million as expected by the answer format
    answer_int = round_half_up(average_profit)
    answer_str = str(answer_int)

    # 6. Persist the answer so that the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
