import argparse
from typing import List

from tools_augmented import (
    list_business_segments,
    list_years_for_segment_metric,
    fetch_metric_value,
    convert_value_to_reporting_units,
    compute_arithmetic_mean,
)

# Target constants
SEGMENT_NAME = "MFC"
METRIC_NAME = "backlog_year_end"
TARGET_YEARS = [2011, 2012, 2013]


def _verify_segment_exists():
    """Ensure that the target business segment is present in the DB."""
    segments: List[str] = list_business_segments()
    if SEGMENT_NAME not in segments:
        raise ValueError(f"Required segment '{SEGMENT_NAME}' not found in database: {segments}")


def _verify_years_available():
    """Check that every target year contains data for the requested metric."""
    available_years = set(list_years_for_segment_metric(SEGMENT_NAME, METRIC_NAME))
    missing = [yr for yr in TARGET_YEARS if yr not in available_years]
    if missing:
        raise ValueError(
            f"Backlog data for {SEGMENT_NAME} is missing for years: {missing}. "
            f"Available years: {sorted(available_years)}"
        )


def _gather_backlog_values_reporting_units() -> List[int]:
    """Fetch backlog figures and convert them into the MD&A reporting units."""
    converted_vals: List[int] = []
    for year in TARGET_YEARS:
        raw_val, unit = fetch_metric_value(SEGMENT_NAME, METRIC_NAME, year)
        converted = convert_value_to_reporting_units(raw_val, unit)
        converted_vals.append(converted)
    return converted_vals


def compute_average_backlog_reporting_units() -> int:
    """Core logic to compute the requested average backlog value."""
    _verify_segment_exists()
    _verify_years_available()

    backlog_vals = _gather_backlog_values_reporting_units()

    # Calculate integer arithmetic mean (floor division as per specification)
    return compute_arithmetic_mean(backlog_vals)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the average backlog at year-end for MFC (2011-2013) "
            "using the augmented tool set."
        )
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer = compute_average_backlog_reporting_units()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
