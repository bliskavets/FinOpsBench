import argparse
from tools_augmented import (
    list_available_tax_metrics,
    list_years_for_metric,
    get_tax_metric_value,
    compute_average,
)


METRIC_OF_INTEREST = "effective income tax rate on continuing operations"


def find_metric_name() -> str:
    """Locate the exact metric string for the effective tax rate.

    The database stores metric names verbatim, but to make the procedure
    robust (and closer to what an agent would do) we first discover all
    metric names and then pick the one that matches our intent rather than
    hard-coding the identifier returned by list_available_tax_metrics().
    """
    metrics = list_available_tax_metrics()
    for m in metrics:
        if m.lower().startswith("effective income tax rate on continuing operations"):
            return m
    raise ValueError("Required metric not found in the database list of metrics")


def main(output_path: str):
    # 1. Identify the correct metric name in the catalogue
    metric_name = find_metric_name()

    # 2. Discover which fiscal years have data for this metric
    candidate_years = list_years_for_metric(metric_name)

    # 3. Keep only the years 2011 and 2012 as specified in the original task
    relevant_years = [y for y in candidate_years if 2011 <= y <= 2012]
    if len(relevant_years) != 2:
        raise ValueError(
            f"Expected exactly the two years 2011 & 2012 – got {relevant_years}"
        )

    # 4. Fetch the metric values for those years
    rates = [get_tax_metric_value(metric_name, y) for y in relevant_years]

    # 5. Compute the average rate
    average_rate = compute_average(rates)

    # 6. Persist the answer
    with open(output_path, "w") as f:
        f.write(str(average_rate))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – compute the average effective income tax rate on continuing operations."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    main(args.output)
