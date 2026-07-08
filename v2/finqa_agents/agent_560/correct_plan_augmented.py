import argparse
from tools_augmented import (
    list_metrics_in_category,
    get_metric_value_for_year,
    compute_sum,
    compute_percent_change,
)


CATEGORY_NAME = "intangibles_2014_net_components"
YEARS = (2007, 2008)


def fetch_component_totals(year: int) -> float:
    """Aggregate all component values for *total intangibles 2014 net* in a given year."""
    component_codes = list_metrics_in_category(CATEGORY_NAME)
    values = []
    for code in component_codes:
        val = get_metric_value_for_year(code, year)
        if val is None:
            raise ValueError(f"Missing value for metric '{code}' in year {year}")
        values.append(val)
    return compute_sum(values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # Step 1: compute the aggregate totals for each year
    total_2007 = fetch_component_totals(YEARS[0])
    total_2008 = fetch_component_totals(YEARS[1])

    # Step 2: compute percentage growth/decline
    pct_change = compute_percent_change(total_2007, total_2008)

    # Step 3: round to nearest whole number and format
    answer = f"{round(pct_change):d}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
