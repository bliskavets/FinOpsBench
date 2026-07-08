import argparse
from tools_augmented import (
    list_available_metrics,
    list_years_for_metric,
    list_metric_sources,
    get_metric_value,
    compute_percent_change,
)


TARGET_METRIC_SUBSTR = "non_operating_income_expense_gaap"
AUTH_SOURCE_PREFERENCE = "10K"  # authoritative filing source
TARGET_YEARS = (2009, 2010)      # (old, new)


def choose_metric_name() -> str:
    """Return the exact metric name that matches *TARGET_METRIC_SUBSTR*.

    We purposely look it up dynamically rather than hard-coding the full string
    to demonstrate a multi-hop retrieval flow using the public tools.
    """
    for name in list_available_metrics():
        if TARGET_METRIC_SUBSTR in name:
            return name
    raise ValueError("Desired metric not present in database.")


def pick_authoritative_source(metric_name: str, year: int) -> str:
    """Select the preferred authoritative data *source* for the given
    metric/year combo.  If our preferred source (AUTH_SOURCE_PREFERENCE) is not
    present, fall back to the first listed source.
    """
    sources = list_metric_sources(metric_name, year)
    if AUTH_SOURCE_PREFERENCE in sources:
        return AUTH_SOURCE_PREFERENCE
    if not sources:
        raise ValueError(f"No sources found for {metric_name} {year}.")
    return sources[0]


def fetch_values(metric_name: str):
    """Retrieve the metric values for the target years using the authoritative
    source logic defined above.  Returns a tuple (value_2009, value_2010).
    """
    values = []
    for yr in TARGET_YEARS:
        source = pick_authoritative_source(metric_name, yr)
        val = get_metric_value(metric_name, yr, source)
        values.append(val)
    return tuple(values)


def derive_answer() -> str:
    """Orchestrate the full reasoning chain and produce the final answer
    string (e.g. "483%")."""
    metric_name = choose_metric_name()

    # Ensure both years are indeed available for the chosen metric (sanity check)
    available_years = list_years_for_metric(metric_name)
    if not all(yr in available_years for yr in TARGET_YEARS):
        raise ValueError("Required years are missing from database.")

    value_2009, value_2010 = fetch_values(metric_name)

    pct_change = compute_percent_change(value_2009, value_2010)
    pct_change_rounded = round(pct_change)

    return f"{pct_change_rounded}%"


def main(output_path: str):
    answer = derive_answer()
    with open(output_path, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()
    main(args.output)
