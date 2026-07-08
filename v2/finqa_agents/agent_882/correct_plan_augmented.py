import argparse
from tools_augmented import (
    get_segment_id,
    get_metric_id,
    get_financial_metric_value,
    compute_percentage,
)


SEGMENT_NAME = "Investing & Lending"
METRIC_EQUITY = "equity securities"
METRIC_TOTAL = "total net revenues"
YEAR = 2014


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute what percentage of total net revenues in the Investing & Lending "
            "segment is attributable to equity securities in 2014 using augmented tools."
        )
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # 1) Resolve human-readable names into internal IDs (multi-hop indirection).
    segment_id = get_segment_id(SEGMENT_NAME)
    metric_equity_id = get_metric_id(METRIC_EQUITY)
    metric_total_id = get_metric_id(METRIC_TOTAL)

    # 2) Fetch raw numeric values for the requested year.
    equity_value = get_financial_metric_value(segment_id, metric_equity_id, YEAR)
    total_value = get_financial_metric_value(segment_id, metric_total_id, YEAR)

    # 3) Convert into percentage string, whole-number rounding by default.
    answer = compute_percentage(equity_value, total_value)

    # 4) Persist the answer so that the evaluator can compare results.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
