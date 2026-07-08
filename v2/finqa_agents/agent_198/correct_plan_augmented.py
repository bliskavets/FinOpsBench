import argparse

from tools_augmented import (
    list_categories,
    get_metrics_by_category,
    get_metric_amount,
)

# Human‐readable constant that describes what we are looking for
TARGET_METRIC = "total net of cash collateral"
TARGET_CATEGORY_KEYWORD = "derivative receivables"  # case-insensitive search term


def locate_category() -> str:
    """Return the exact category name that matches our keyword.

    We cannot assume the exact spelling/casing stored in the DB, so we scan
    the available categories and perform a case-insensitive match that *contains*
    the keyword (makes code resilient to e.g. "Derivative Receivables & Gains").
    """
    for cat in list_categories():
        if TARGET_CATEGORY_KEYWORD.lower() in cat.lower():
            return cat
    raise ValueError("Could not locate the intended category in the DB.")


def locate_metric(category_name: str) -> str:
    """Within the given category, find the metric we need (case-insensitive)."""
    for metric in get_metrics_by_category(category_name):
        if metric.lower() == TARGET_METRIC.lower():
            return metric
    raise ValueError(
        f"Metric '{TARGET_METRIC}' not found inside category '{category_name}'."
    )


def compute_decrease(metric_name: str, year_older: int, year_newer: int) -> int:
    """Return the positive decrease from older → newer year (older − newer)."""
    amt_older = get_metric_amount(metric_name, year_older)
    amt_newer = get_metric_amount(metric_name, year_newer)

    if amt_older is None or amt_newer is None:
        raise ValueError("Amounts for requested years could not be retrieved.")

    return amt_older - amt_newer


def main(output_path: str):
    category = locate_category()
    metric = locate_metric(category)
    decrease_value = compute_decrease(metric, 2017, 2018)

    with open(output_path, "w") as f:
        f.write(str(decrease_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan using augmented tools to compute the required decrease."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    main(args.output)