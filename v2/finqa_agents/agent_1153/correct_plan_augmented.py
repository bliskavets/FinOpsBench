import argparse

from tools_augmented import (
    get_metric_names_for_year,
    get_metric_amount,
    compute_difference,
    format_one_decimal,
)


def _ensure_metric_present(year: int, desired_metric: str = "net_revenue") -> None:
    """Guard clause: verify *desired_metric* exists for the given *year*.

    Although we know the synthetic DB includes the needed rows, checking at
    runtime mirrors how an agent might first inspect the available metrics
    before retrieving a specific one.
    """
    metrics = get_metric_names_for_year(year)
    if desired_metric not in metrics:
        raise RuntimeError(
            f"Metric '{desired_metric}' is not recorded for fiscal year {year}."
        )


def main() -> str:
    """Derive the change in *net_revenue* from 2006 to 2007 using the
    augmented toolset.

    The logic deliberately follows a multi-hop pattern analogous to what an
    LLM-powered agent would perform:

    1. Confirm that the financial metric of interest (net_revenue) is available
       for each target year (2006 and 2007).
    2. Pull the numeric amounts for those years.
    3. Compute the arithmetic difference (2007 − 2006).
    4. Format the result with one decimal place, matching disclosure style.
    """

    target_metric = "net_revenue"
    year_earlier = 2006
    year_later = 2007

    # Step 1: sanity-check availability of the metric for both years.
    _ensure_metric_present(year_earlier, target_metric)
    _ensure_metric_present(year_later, target_metric)

    # Step 2: fetch the raw values.
    value_earlier = get_metric_amount(year_earlier, target_metric)
    value_later = get_metric_amount(year_later, target_metric)

    # Step 3: arithmetic difference.
    delta = compute_difference(value_later, value_earlier)

    # Step 4: presentation formatting.
    return format_one_decimal(delta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the net change in net revenue between 2006 and 2007 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer.")
    args = parser.parse_args()

    answer_str = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)
