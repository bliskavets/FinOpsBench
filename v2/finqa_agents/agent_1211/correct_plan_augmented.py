import argparse
from typing import List

# Import the richer tool-layer that sits on top of the *augmented* DB schema.
from tools_augmented import (
    get_metric_id,
    list_years_for_metric,
    get_metric_value_for_year,
    compute_average,
)


def main() -> None:
    """Deterministically compute the required answer (average tax benefit) using
    only the public tools provided in `tools_augmented.py`.  No SQL or table
    knowledge is leaked – we strictly rely on the abstractions.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer string will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve the *metric_id* for the human-readable name "tax_benefit"
    # ------------------------------------------------------------------
    tax_metric_id: int = get_metric_id("tax_benefit")

    # ------------------------------------------------------------------
    # 2) Enumerate every fiscal year in which the database stores a value
    #    for that metric – expected → [2007, 2008, 2009]
    # ------------------------------------------------------------------
    years: List[int] = list_years_for_metric(tax_metric_id)

    # ------------------------------------------------------------------
    # 3) Fetch the numeric value (in millions) for each year collected
    # ------------------------------------------------------------------
    yearly_values: List[float] = [
        get_metric_value_for_year(tax_metric_id, yr) for yr in years
    ]

    # ------------------------------------------------------------------
    # 4) Compute the arithmetic mean, rounded to two decimal places
    # ------------------------------------------------------------------
    average_tax_benefit: float = compute_average(yearly_values)

    # ------------------------------------------------------------------
    # 5) Persist the answer so the evaluation harness can read it.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(average_tax_benefit))


if __name__ == "__main__":
    main()
