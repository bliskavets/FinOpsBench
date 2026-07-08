import argparse
import math

# Import augmented toolset (operates over the richer DB)
from tools_augmented import (
    search_metric,
    list_available_years,
    retrieve_metric_value,
)


def locate_adjusted_metric() -> str:
    """Return the canonical metric name for the *Adjusted Effective Tax Rate*.

    We purposefully use the generic *search* helper instead of hard-coding the
    metric name so that the reasoning path involves an extra hop.
    """
    # Keyword search is case-insensitive and may return multiple matches.
    matches = search_metric("adjusted effective tax rate")
    if not matches:
        raise ValueError("Adjusted Effective Tax Rate metric not found in DB.")

    # The first (and only) match in our synthetic DB will be the correct one.
    return matches[0]


def fetch_tax_rates(metric_name: str, years: tuple) -> tuple:
    """Fetch the metric values for the requested years (returns a tuple)."""
    # Sanity check: make sure each year exists for this metric (extra hop)
    available = set(list_available_years(metric_name))
    for y in years:
        if y not in available:
            raise ValueError(f"Year {y} not available for metric '{metric_name}'.")

    return tuple(retrieve_metric_value(metric_name, y) for y in years)


def compute_variation(rate1: float, rate2: float) -> float:
    """Return absolute variation rounded to one decimal place."""
    return round(abs(rate1 - rate2), 1)


def main():
    parser = argparse.ArgumentParser(
        description="Compute variation in Adjusted Effective Tax Rate between 2018 and 2019 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # 1. Locate the proper metric via search (hop 1)
    metric_name = locate_adjusted_metric()

    # 2. Confirm years and fetch values (hop 2 & 3)
    YEAR_2019, YEAR_2018 = 2019, 2018
    rate_2019, rate_2018 = fetch_tax_rates(metric_name, (YEAR_2019, YEAR_2018))

    # 3. Compute variation (final hop)
    variation = compute_variation(rate_2019, rate_2018)
    answer = f"{variation}%"

    # Persist answer for evaluator
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()