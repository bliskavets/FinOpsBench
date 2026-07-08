import argparse
from tools_augmented import (
    get_segment_id_by_name,
    get_metric_id_by_name,
    get_raw_financial_result,
    convert_value_to_millions_usd,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: resolve catalogue names to IDs
    # ------------------------------------------------------------------
    segment_id = get_segment_id_by_name("Institutional Client Services")
    metric_id = get_metric_id_by_name("Pre-Tax Earnings")

    # ------------------------------------------------------------------
    # Step 2: fetch *raw* financial numbers (value + unit) for 2014 & 2013
    # ------------------------------------------------------------------
    raw_2014, unit_2014 = get_raw_financial_result(segment_id, metric_id, 2014)
    raw_2013, unit_2013 = get_raw_financial_result(segment_id, metric_id, 2013)

    # ------------------------------------------------------------------
    # Step 3: convert both numbers to the canonical unit = millions USD
    # ------------------------------------------------------------------
    value_2014_mln = convert_value_to_millions_usd(raw_2014, unit_2014)
    value_2013_mln = convert_value_to_millions_usd(raw_2013, unit_2013)

    # ------------------------------------------------------------------
    # Step 4: compute the percentage change and round per disclosure style
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(value_2014_mln, value_2013_mln)
    pct_change_rounded = round(pct_change)

    answer = f"{pct_change_rounded}%"

    # ------------------------------------------------------------------
    # Step 5: persist the answer
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
