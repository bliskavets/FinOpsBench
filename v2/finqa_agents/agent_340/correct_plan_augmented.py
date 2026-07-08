import argparse

from tools_augmented import (
    find_companies_by_keyword,
    list_metric_types,
    list_measurement_dates,
    get_metric_value,
    calculate_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute cumulative total return for Apple Inc. between its first and last recorded fiscal year-end dates by chaining augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the exact company name that contains the keyword "apple".
    # ------------------------------------------------------------------
    matching_names = find_companies_by_keyword("apple")
    if not matching_names:
        raise RuntimeError("No company containing keyword 'apple' found in DB.")
    # There should only be one – "Apple Inc." – but choose the first defensively.
    company_name = matching_names[0]

    # ------------------------------------------------------------------
    # 2. Discover which metric types are recorded for this company and
    #    select the required one: "cumulative_total".
    # ------------------------------------------------------------------
    metric_types = list_metric_types(company_name)
    if "cumulative_total" not in metric_types:
        raise RuntimeError("Required metric 'cumulative_total' missing for Apple Inc.")
    metric = "cumulative_total"

    # ------------------------------------------------------------------
    # 3. Retrieve the chronological list of dates for which this metric is
    #    available and select the first and last (earliest / latest).
    # ------------------------------------------------------------------
    dates = list_measurement_dates(company_name, metric)
    if not dates:
        raise RuntimeError("No measurement dates returned for Apple Inc. cumulative_total.")

    first_date = dates[0]   # earliest (expected 2007-09-30)
    last_date = dates[-1]   # latest   (expected 2012-09-30)

    # ------------------------------------------------------------------
    # 4. Fetch the metric values on those two boundary dates.
    # ------------------------------------------------------------------
    initial_val = get_metric_value(company_name, metric, first_date)
    final_val = get_metric_value(company_name, metric, last_date)

    # ------------------------------------------------------------------
    # 5. Compute the cumulative return as an absolute difference.
    # ------------------------------------------------------------------
    cumulative_return = calculate_difference(initial_val, final_val)

    # ------------------------------------------------------------------
    # 6. Format as integer if applicable (should be 337) and write output.
    # ------------------------------------------------------------------
    if float(cumulative_return).is_integer():
        answer_str = str(int(cumulative_return))
    else:
        answer_str = str(cumulative_return)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
