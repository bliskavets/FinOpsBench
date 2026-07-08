import argparse

from tools_augmented import (
    get_segment_id,
    get_metric_id,
    fetch_financial_value,
    calculate_percentage,
)


def main():
    """Compute the Theme Parks operating profit margin for 2014 using the
    higher-level abstractions exposed in tools_augmented.py.  The procedure
    purposefully follows multiple hops that an LLM agent would need to mimic:

    1. Resolve internal identifiers for the business segment and the two
       required metrics (revenue and operating income before D&A).
    2. Retrieve the numeric facts for each (year, segment, metric) tuple.
    3. Combine the raw numbers into the requested derived metric – the
       operating profit margin – expressed as a whole-number percentage.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # --------------------------- Hop 1 -----------------------------------
    # Translate human-readable names into internal database ids.
    theme_parks_sid = get_segment_id("Theme Parks")
    revenue_mid = get_metric_id("revenue")
    op_inc_mid = get_metric_id("operating_income_before_depr_amort")

    # --------------------------- Hop 2 -----------------------------------
    # Fetch the raw 2014 figures (in millions of USD).
    year = 2014
    revenue_2014 = fetch_financial_value(year, theme_parks_sid, revenue_mid)
    operating_income_2014 = fetch_financial_value(year, theme_parks_sid, op_inc_mid)

    # --------------------------- Hop 3 -----------------------------------
    # Calculate the operating profit margin (rounded to whole percent).
    margin_str = calculate_percentage(operating_income_2014, revenue_2014, round_to_whole=True)

    # Persist the result.
    with open(args.output, "w") as f:
        f.write(margin_str)


if __name__ == "__main__":
    main()
