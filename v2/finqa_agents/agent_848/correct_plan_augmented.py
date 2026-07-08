import argparse
from tools_augmented import (
    list_metric_categories,
    get_metrics_by_category,
    get_years_for_metric,
    fetch_metric_amount,
)


def locate_metric(target_metric: str, target_category_hint: str = "securitization") -> str:
    """Identify the *exact* metric name stored in the DB that matches
    `target_metric` (case-insensitive).  We purposely use an extra indirection
    via the *category* to demonstrate a multi-hop reasoning chain.

    Steps:
      1. Discover all categories, check that the hinted one exists.
      2. Enumerate metrics within that category.
      3. Return the canonical metric name that matches our target.
    """
    categories = [c.lower() for c in list_metric_categories()]
    if target_category_hint.lower() not in categories:
        raise ValueError(f"Category '{target_category_hint}' not found in DB")

    metrics = get_metrics_by_category(target_category_hint)
    for m in metrics:
        if m.lower() == target_metric.lower():
            return m  # return canonical stored name (incl. exact casing)

    raise ValueError(
        f"Metric '{target_metric}' not present under category '{target_category_hint}'"
    )


def compute_yearly_difference(metric_name: str, newer_year: int, older_year: int) -> float:
    """Fetch numeric values for `metric_name` in two years and return the
    difference *newer – older* rounded to one decimal place."""
    available_years = get_years_for_metric(metric_name)
    if newer_year not in available_years or older_year not in available_years:
        raise ValueError(
            f"Data for years {newer_year}/{older_year} missing for metric '{metric_name}'"
        )

    amt_new = fetch_metric_amount(metric_name, newer_year)
    amt_old = fetch_metric_amount(metric_name, older_year)
    return round(amt_new - amt_old, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write final answer")
    args = parser.parse_args()

    target_metric_human = "proceeds from new securitizations"

    # Multi-hop discovery chain ------------------------------------------------
    canonical_metric = locate_metric(target_metric_human, target_category_hint="securitization")
    answer = compute_yearly_difference(canonical_metric, newer_year=2008, older_year=2007)

    # -------------------------------------------------------------------------
    with open(args.output, "w") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()
