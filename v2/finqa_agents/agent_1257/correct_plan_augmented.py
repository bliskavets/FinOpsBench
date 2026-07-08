import argparse
from typing import List

from tools_augmented import (
    list_segments,
    get_segment_id,
    list_metric_types,
    get_metric_type_id,
    list_years_for_segment,
    get_metric_value,
    compute_average,
)

# We are interested in the Space Systems segment and its operating profit
TARGET_SEGMENT_NAME = "Space Systems"
TARGET_METRIC_NAME = "operating_profit"
TARGET_YEARS = {2011, 2012, 2013}


def discover_segment_id() -> int:
    """Find and return the segment_id for the requested segment name."""
    segments = list_segments()
    if TARGET_SEGMENT_NAME not in segments:
        raise ValueError(f"Expected segment '{TARGET_SEGMENT_NAME}' to exist, found: {segments}")
    return get_segment_id(TARGET_SEGMENT_NAME)


def discover_metric_type_id() -> int:
    """Find and return the metric_type_id for operating profit."""
    metrics = list_metric_types()
    if TARGET_METRIC_NAME not in metrics:
        raise ValueError(f"Expected metric '{TARGET_METRIC_NAME}' to exist, found: {metrics}")
    return get_metric_type_id(TARGET_METRIC_NAME)


def collect_operating_profits(segment_id: int, metric_id: int) -> List[float]:
    """Collect operating profit values (as floats) for 2011–2013 inclusive."""
    available_years = set(list_years_for_segment(TARGET_SEGMENT_NAME))
    missing = TARGET_YEARS.difference(available_years)
    if missing:
        raise ValueError(f"Missing data for years: {sorted(missing)}")

    profits: List[float] = []
    for year in sorted(TARGET_YEARS):
        value = get_metric_value(segment_id, metric_id, year)
        profits.append(value)
    return profits


def main():
    parser = argparse.ArgumentParser(description="Compute average Space Systems operating profit (2011–2013)")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    seg_id = discover_segment_id()
    met_id = discover_metric_type_id()
    profits = collect_operating_profits(seg_id, met_id)

    avg_profit = round(compute_average(profits))  # round to nearest integer per requirement
    answer = str(int(avg_profit))

    with open(args.output, "w") as f:
        f.write(answer)

    # Print for convenience when run directly
    print(answer)


if __name__ == "__main__":
    main()
