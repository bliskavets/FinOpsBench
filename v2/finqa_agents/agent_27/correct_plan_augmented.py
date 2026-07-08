import argparse

from tools_augmented import (
    get_metric_id,
    get_year_id,
    get_metric_value,
    compute_difference,
    format_as_percentage,
)


def main():
    """Compute the year-over-year change in *operating profit margins – as
    adjusted* from 2015 to 2016 using the **augmented** tool suite.

    Although a shortcut tool (`get_metric_value_by_name`) exists, here we take
    a slightly more granular multi-hop path on purpose to illustrate how an
    agent *could* chain several helpers together:

        1. Translate the human-readable metric name to its internal `metric_id`.
        2. Translate calendar years to their internal `year_id`s.
        3. Fetch the numeric values via `get_metric_value`.
        4. Compute the difference and format it as a percentage string.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Identify the metric and years in internal DB terms
    # ------------------------------------------------------------------
    metric_name = "operating_profit_margin_adj"
    metric_id = get_metric_id(metric_name)
    year_id_2016 = get_year_id(2016)
    year_id_2015 = get_year_id(2015)

    # ------------------------------------------------------------------
    # 2️⃣  Retrieve the two numeric values needed for the calculation
    # ------------------------------------------------------------------
    margin_2016 = get_metric_value(metric_id, year_id_2016)
    margin_2015 = get_metric_value(metric_id, year_id_2015)

    # ------------------------------------------------------------------
    # 3️⃣  Compute the year-over-year difference and format the result
    # ------------------------------------------------------------------
    diff_value = compute_difference(later_value=margin_2016, earlier_value=margin_2015)
    answer = format_as_percentage(diff_value)  # e.g. "1.6%"

    # ------------------------------------------------------------------
    # 4️⃣  Persist the answer so the evaluation harness can verify it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)

    return answer


if __name__ == "__main__":
    main()