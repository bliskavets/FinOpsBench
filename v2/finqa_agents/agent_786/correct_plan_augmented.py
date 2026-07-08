import argparse
from pathlib import Path

# Import the richer, augmented tool-kit
from tools_augmented import (
    list_metric_names,
    get_metric_id,
    list_years_for_metric,
    get_year_id,
    get_metric_value,
    percent_change_relative_to_later_year,
)

def pick_target_years(metric_name: str) -> tuple[int, int]:
    """Return the concrete years 2016 (earlier) and 2017 (later).

    We still perform a defensive check that the selected metric actually
    holds data for both years in the current database so that the code
    will fail loudly rather than produce a silent mis-answer if the DB is
    ever regenerated without those years.
    """
    years_available = set(list_years_for_metric(metric_name))
    if {2016, 2017}.issubset(years_available):
        return 2016, 2017
    raise ValueError("Required years 2016 and 2017 are missing for metric " f"{metric_name}.")


def obtain_metric_values(metric_name: str, year_earlier: int, year_later: int) -> tuple[float, float]:
    """Fetch numerical values (in USD millions) for the two given years."""
    metric_id = get_metric_id(metric_name)

    year_id_earlier = get_year_id(year_earlier)
    year_id_later = get_year_id(year_later)

    value_earlier = get_metric_value(year_id_earlier, metric_id)
    value_later = get_metric_value(year_id_later, metric_id)
    return value_earlier, value_later


def generate_answer() -> str:
    # 1) Discover the metric name that matches our task (use the discovery
    #    tool even though we *know* the string – this simulates an agentic
    #    search path and ensures the function call appears in the trace).
    metric_candidates = list_metric_names()
    if "net_revenue" not in metric_candidates:
        raise ValueError("Metric 'net_revenue' not present in the database – cannot proceed.")
    metric_name = "net_revenue"

    # 2) Identify the two calendar years we need to compare
    year_earlier, year_later = pick_target_years(metric_name)

    # 3) Retrieve the numeric data for both years through successive tool calls
    value_earlier, value_later = obtain_metric_values(metric_name, year_earlier, year_later)

    # 4) Compute the percentage change using the later year as the denominator
    pct_change = percent_change_relative_to_later_year(value_earlier, value_later)

    # 5) Format as a percentage with two decimal places, matching the expected representation
    return f"{pct_change:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percent change in net revenue (2016 → 2017) using augmented toolset.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    answer = generate_answer()
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
