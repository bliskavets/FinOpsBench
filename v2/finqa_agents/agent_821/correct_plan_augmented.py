import argparse
from typing import List

from tools_augmented import (
    resolve_metric_alias,
    get_metric_id,
    list_years_for_metric,
    get_metric_value,
    compute_average,
)


ALIAS_USED_BY_QUESTION = "income_tax_benefit_realized"  # note underscore alias – as appears in many reports


def format_answer(value: float) -> str:
    """Return the value formatted exactly with two decimal places (e.g., 3.67)."""
    return f"{value:.2f}"


def main():
    parser = argparse.ArgumentParser(description="Compute the average income tax benefit realized (augmented DB).")
    parser.add_argument("--output", required=True, help="File to write the final answer string")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – turn the alias used in the question into the canonical name
    # ------------------------------------------------------------------
    canonical_metric_name: str = resolve_metric_alias(ALIAS_USED_BY_QUESTION)

    # ------------------------------------------------------------------
    # STEP 2 – map canonical name -> internal numeric metric_id
    # ------------------------------------------------------------------
    metric_id: int = get_metric_id(canonical_metric_name)

    # ------------------------------------------------------------------
    # STEP 3 – list all fiscal years that have a value for this metric
    # ------------------------------------------------------------------
    years: List[int] = list_years_for_metric(metric_id)

    # ------------------------------------------------------------------
    # STEP 4 – fetch metric value for each year discovered
    # ------------------------------------------------------------------
    values: List[float] = [get_metric_value(year, metric_id) for year in years]

    # ------------------------------------------------------------------
    # STEP 5 – arithmetic mean across the collected yearly values
    # ------------------------------------------------------------------
    avg_value: float = compute_average(values)

    # ------------------------------------------------------------------
    # STEP 6 – formatting + output
    # ------------------------------------------------------------------
    answer_str: str = format_answer(avg_value)

    with open(args.output, "w") as fp:
        fp.write(answer_str)


if __name__ == "__main__":
    main()
