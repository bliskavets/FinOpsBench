import argparse

from tools_augmented import (
    search_items_by_keyword,
    list_years_for_item,
    get_consolidated_working_capital,
    format_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File where the computed answer will be stored"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the exact name of the metric that contains the phrase
    #    "working capital" (we simulate the discovery process instead of
    #    hard-coding the literal string).
    # ------------------------------------------------------------------
    matching_items = search_items_by_keyword("working capital")
    if not matching_items:
        raise RuntimeError("No financial item containing 'working capital' found in DB.")

    # There should be an exact match; if multiple are returned, select the
    # canonical one (alphabetically first suffices for deterministic output).
    metric_name = sorted(matching_items)[0]

    # ------------------------------------------------------------------
    # 2) Discover which fiscal years have data for this metric in the
    #    consolidated segment.  Ensure we have both 2011 and 2012.
    # ------------------------------------------------------------------
    available_years = list_years_for_item(metric_name, segment="consolidated")
    if not {2011, 2012}.issubset(set(available_years)):
        raise RuntimeError("Required fiscal years are missing from the dataset.")

    # ------------------------------------------------------------------
    # 3) Retrieve the consolidated working-capital amounts for 2011 & 2012.
    # ------------------------------------------------------------------
    wc_2011 = get_consolidated_working_capital(2011)
    wc_2012 = get_consolidated_working_capital(2012)

    if wc_2011 is None or wc_2012 is None:
        raise RuntimeError("Unable to fetch working-capital data for both years.")

    # ------------------------------------------------------------------
    # 4) Compute and format the percentage change from 2011 to 2012.
    # ------------------------------------------------------------------
    answer = format_percentage_change(wc_2012, wc_2011)

    # ------------------------------------------------------------------
    # 5) Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()