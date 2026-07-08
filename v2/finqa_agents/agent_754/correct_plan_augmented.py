import argparse
from typing import List

from tools_augmented import (
    get_primary_company_name,
    get_company_id,
    list_metric_categories,
    list_metrics_for_company_in_category,
    get_metric_id,
    get_metric_value,
    get_year_range,
    compute_average,
)


def locate_target_metric(company_id: int, target_substring: str) -> str:
    """Search all categories/metrics for the company until we find one that
    contains `target_substring` (case-insensitive). Return its *exact* metric
    name as stored in the DB. Raises ValueError if not found.
    This indirection forces the user of the tools to combine multiple helper
    calls (multi-hop) rather than hard-coding the metric name.
    """
    for category in list_metric_categories(company_id):
        for metric_name in list_metrics_for_company_in_category(company_id, category):
            if target_substring.lower() in metric_name.lower():
                return metric_name
    raise ValueError(f"Metric containing '{target_substring}' not found for company_id={company_id}")


def fetch_metric_values(metric_id: int, years: List[int]) -> List[float]:
    """Pull the numeric values for the specified years in order."""
    return [get_metric_value(metric_id, yr) for yr in years]


def main():
    parser = argparse.ArgumentParser(
        description="Compute average proceeds from sales of property and equipment (2015-2017) using augmented tools"
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: Identify the reporting company referenced by the scenario.
    company_name = get_primary_company_name()
    company_id = get_company_id(company_name)

    # Step 2: Dynamically locate the target metric for the company.
    target_metric_name = locate_target_metric(company_id, "proceeds_from_sales_of_property_and_equipment")
    metric_id = get_metric_id(company_id, target_metric_name)

    # Step 3: Define the year range 2015-2017 (inclusive) using the helper.
    years = get_year_range(2015, 2017)

    # Step 4: Retrieve numeric values and compute their average.
    values = fetch_metric_values(metric_id, years)
    average_value = compute_average(values, round_to=2)

    # Step 5: Persist the result.
    with open(args.output, "w") as f:
        f.write(str(average_value))


if __name__ == "__main__":
    main()
