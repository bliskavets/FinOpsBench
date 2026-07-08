import argparse
from typing import List

from tools import (
    list_available_metrics,
    list_years_for_metric,
    get_metric_amount_for_year,
)


def find_metric_name(target_keywords: List[str]) -> str:
    """Pick the metric name that contains *all* the target keywords.

    We do a simple case-insensitive substring match so that the plan remains
    agnostic to the precise metric identifier chosen when the database was
    built.
    """
    candidates = list_available_metrics()
    lowered = [c.lower() for c in candidates]

    for cand, low in zip(candidates, lowered):
        if all(kw.lower() in low for kw in target_keywords):
            return cand
    raise ValueError("Suitable metric not found in the database")


def compute_total_cash_flows(years: List[int]) -> int:
    """Sum the cash-flow amounts for the specified list of years."""
    metric = find_metric_name(["cash", "flows", "retained", "interests"])
    total = 0
    for y in years:
        amt = get_metric_amount_for_year(metric, y)
        if amt is None:
            raise ValueError(f"No data for year {y} and metric '{metric}'")
        total += amt
    return total


def main(output_path: str):
    # We are asked for the years 2013, 2012 and 2011 specifically.
    years_of_interest = [2013, 2012, 2011]
    answer_int = compute_total_cash_flows(years_of_interest)
    answer_str = str(answer_int)

    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()
    main(args.output)