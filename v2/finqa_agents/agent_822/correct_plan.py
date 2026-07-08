import argparse
from tools import (
    list_available_financial_metrics,
    get_metric_value,
    compute_difference,
)


def main():
    parser = argparse.ArgumentParser(description="Correct plan to compute change in risk-weighted assets (2012 – 2011)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which financial metrics exist in the database.
    # ------------------------------------------------------------------
    available_metrics = list_available_financial_metrics()

    # The metric we need is the one that tracks risk-weighted assets.
    # We search for a table that contains the words "risk" and "weighted" just
    # to demonstrate reasoning instead of hard-coding the exact table name.
    target_metric = None
    for metric in available_metrics:
        if "risk" in metric and "weighted" in metric:
            target_metric = metric
            break

    if target_metric is None:
        raise RuntimeError("Could not locate risk-weighted assets metric in DB tables: " + str(available_metrics))

    # ------------------------------------------------------------------
    # 2. Retrieve the two yearly values needed for the computation.
    # ------------------------------------------------------------------
    rwa_2012 = get_metric_value(target_metric, 2012)
    rwa_2011 = get_metric_value(target_metric, 2011)

    # ------------------------------------------------------------------
    # 3. Compute the year-over-year change (2012 – 2011).
    # ------------------------------------------------------------------
    change = compute_difference(rwa_2012, rwa_2011)

    # ------------------------------------------------------------------
    # 4. Persist the result to the requested output file.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
