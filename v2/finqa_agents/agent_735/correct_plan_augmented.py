import argparse
from typing import List, Dict, Optional

from tools_augmented import (
    list_available_fiscal_years,
    list_metrics_available_for_year,
    fetch_metric_amount,
)


def compute_greatest_beginning_allowance_balance() -> int:
    """Determine the greatest *beginning allowance balance* (in millions)
    across every fiscal year represented in the augmented database.

    The algorithm intentionally takes **three reasoning hops** using the
    augmented tool suite:

    1. list_available_fiscal_years() – discover which fiscal years exist.
    2. list_metrics_available_for_year(year) – for each year, confirm that
       the metric "beginning_balance" is recorded (guards against missing
       data and forces an extra hop).
    3. fetch_metric_amount(year, "beginning_balance") – retrieve the amount
       for those years where the metric is present.

    Finally, the routine returns the maximum amount found.
    """

    fiscal_years: List[str] = list_available_fiscal_years()
    if not fiscal_years:
        raise RuntimeError("No fiscal years available in the database.")

    metric_name = "beginning_balance"
    greatest_balance: Optional[int] = None

    for yr in fiscal_years:
        # Hop 2 – ensure the desired metric exists for this year.
        metrics_for_year = list_metrics_available_for_year(yr)
        if metric_name not in metrics_for_year:
            # Metric missing – skip this year (robustness + extra hop)
            continue

        # Hop 3 – fetch the numeric amount.
        amt = fetch_metric_amount(yr, metric_name)
        if amt is None:
            # Should not occur, but stay defensive.
            continue

        if (greatest_balance is None) or (amt > greatest_balance):
            greatest_balance = amt

    if greatest_balance is None:
        raise RuntimeError("Unable to compute greatest beginning allowance balance – data missing.")

    return greatest_balance


def main():
    parser = argparse.ArgumentParser(
        description="Compute the greatest beginning allowance balance (augmented version)."
    )
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()

    answer = compute_greatest_beginning_allowance_balance()

    # Write answer as plain string
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
