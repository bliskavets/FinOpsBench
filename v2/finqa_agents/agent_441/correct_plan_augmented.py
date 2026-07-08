import argparse
from typing import List

from tools_augmented import (
    search_canonical_metrics_by_keyword,
    list_years_for_metric,
    get_metric_amount_for_year,
)


# ---------------------------------------------------------------------------
# Helper functions                                                            
# ---------------------------------------------------------------------------

def locate_metric_using_keywords(keywords: List[str]) -> str:
    """Return the *single* canonical metric name that contains **all** keywords.

    We leverage the coarse `search_canonical_metrics_by_keyword` tool multiple
    times (one per keyword) and then intersect the results so that only metric
    names that satisfy *all* keywords survive.  If several metrics still
    satisfy all keywords we pick the first (deterministically sorted).  An
    error is raised if no metric satisfies the constraint.
    """
    if not keywords:
        raise ValueError("Keyword list must be non-empty")

    # Start with the set of candidates that match the first keyword
    common: set[str] = set(search_canonical_metrics_by_keyword(keywords[0]))

    # Intersect with the result sets for the remaining keywords
    for kw in keywords[1:]:
        common &= set(search_canonical_metrics_by_keyword(kw))

    if not common:
        raise ValueError("No canonical metric matches all provided keywords")

    return sorted(common)[0]  # deterministic


def compute_total_for_years(metric_name: str, years: List[int]) -> int:
    """Sum the amounts for a list of years for the specified metric."""
    total = 0
    for yr in years:
        amount = get_metric_amount_for_year(metric_name, yr)
        if amount is None:
            raise ValueError(f"Missing data for year {yr} and metric {metric_name}")
        total += amount
    return total


# ---------------------------------------------------------------------------
# Main entry-point                                                            
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Question asks: "in millions for 2013 , 2012 , and 2011 , what was the
    # total cash flows on retained interests?"

    # 1) Discover the correct metric programmatically -----------------------
    key_words = ["cash", "retained", "interests"]
    metric = locate_metric_using_keywords(key_words)

    # 2) Verify that the needed years exist (optional safety check) ---------
    required_years = [2013, 2012, 2011]
    available_years = list_years_for_metric(metric)
    for yr in required_years:
        if yr not in available_years:
            raise ValueError(f"Year {yr} not present for metric {metric}")

    # 3) Aggregate -----------------------------------------------------------
    answer_int = compute_total_for_years(metric, required_years)
    answer_str = str(answer_int)

    # 4) Persist result ------------------------------------------------------
    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()
    main(args.output)