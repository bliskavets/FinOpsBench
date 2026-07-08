import argparse

from tools import list_available_metrics, get_metric_amount_for_year


TARGET_METRIC = "total net of cash collateral"


def find_exact_metric_name() -> str:
    """Return the exact name stored in the DB that corresponds to
    'total net of cash collateral'.  The stored name might differ only in
    case, so we perform a case‐insensitive search against the list of
    available metrics.
    """
    metrics = list_available_metrics()
    for m in metrics:
        if m.lower() == TARGET_METRIC.lower():
            return m
    raise ValueError(
        "Metric for 'total net of cash collateral' not found in the database."
    )


def compute_decrease(metric_name: str, year_newer: int, year_older: int) -> int:
    """Compute the decrease (older year minus newer year) for the given metric.

    A positive result means the value went down from the older year to the
    newer year.
    """
    amount_newer = get_metric_amount_for_year(metric_name, year_newer)
    amount_older = get_metric_amount_for_year(metric_name, year_older)

    if amount_newer is None or amount_older is None:
        raise ValueError(
            f"Amounts for years {year_newer} and/or {year_older} not found for metric '{metric_name}'."
        )

    return amount_older - amount_newer


def main(output_path: str):
    metric_name_in_db = find_exact_metric_name()
    decrease_value = compute_decrease(metric_name_in_db, 2018, 2017)

    # Write the numeric answer as plain text (no extra formatting)
    with open(output_path, "w") as f:
        f.write(str(decrease_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the decrease observed in the total net of cash collateral between 2017 and 2018."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer should be written."
    )
    args = parser.parse_args()
    main(args.output)
