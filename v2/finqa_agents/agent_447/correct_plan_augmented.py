import argparse
from pathlib import Path

# Import the public tool layer that sits on top of the augmented DB
from tools_augmented import (
    list_metrics_by_category,
    fetch_metric_id,
    fetch_value_by_id,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Destination file where the computed answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  – Enumerate all metrics under the *credit-risk* umbrella.
    #           We know from the narrative that the two relevant metrics
    #           (avg exposure & derivative receivables) live in this bucket.
    # ------------------------------------------------------------------
    credit_risk_metrics = list_metrics_by_category("credit-risk")

    # We expect these two canonical metric names to be present.
    AVG_METRIC_NAME = "avg_exposure_three_year"
    REC_METRIC_NAME = "derivative_receivables_net_all_collateral"

    if AVG_METRIC_NAME not in credit_risk_metrics or REC_METRIC_NAME not in credit_risk_metrics:
        raise RuntimeError("Required metrics are missing from the credit-risk category.")

    # ------------------------------------------------------------------
    # Step-2  – Resolve *metric IDs* (numeric primary keys) for the two items.
    # ------------------------------------------------------------------
    avg_metric_id = fetch_metric_id(AVG_METRIC_NAME)
    rec_metric_id = fetch_metric_id(REC_METRIC_NAME)

    # ------------------------------------------------------------------
    # Step-3  – Pull the 2017 amounts (in billions) for each metric.
    # ------------------------------------------------------------------
    YEAR = 2017
    avg_2017 = fetch_value_by_id(avg_metric_id, YEAR)  # -> 29.0
    rec_2017 = fetch_value_by_id(rec_metric_id, YEAR)  # -> 40.4

    # ------------------------------------------------------------------
    # Step-4  – Compute the percentage and persist the answer.
    # ------------------------------------------------------------------
    answer = compute_percentage(avg_2017, rec_2017)  # expected "72%"

    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
