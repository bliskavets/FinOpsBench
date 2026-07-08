import argparse
from pathlib import Path

# Import ONLY the public tools that an agent would also be able to use
from tools_augmented import (
    list_metric_types,
    list_years_for_metric,
    get_metric_amount,
    compute_average,
)


TARGET_METRIC = "additions"  # The metric explicitly referenced in the question
LOWER_BOUND_YEAR = 2006       # inclusive range boundaries stated in the prompt
UPPER_BOUND_YEAR = 2009       # inclusive


def _ensure_target_metric_exists() -> None:
    """Safety check – abort (with a clear error) if the target metric is missing."""
    available_metrics = list_metric_types()
    if TARGET_METRIC not in available_metrics:
        raise RuntimeError(
            f"Required metric '{TARGET_METRIC}' not found in DB. Available: {available_metrics}"
        )


def solve() -> int:
    """Derive the average *additions* for fiscal years 2006–2009 (inclusive).

    Logical trajectory (mirrors what a tool-using agent should perform):
      1. Confirm the metric we care about exists.
      2. Obtain every fiscal year that carries at least one 'additions' value.
      3. Restrict that list to the 2006-2009 window demanded by the prompt.
      4. For every remaining year, fetch the numeric amount for 'additions'.
      5. Compute and return the arithmetic mean, expressed as a whole integer.
    """
    _ensure_target_metric_exists()

    # Step 2 – list all years with the metric present
    candidate_years = list_years_for_metric(TARGET_METRIC)

    # Step 3 – apply the 2006-2009 filter
    relevant_years = [y for y in candidate_years if LOWER_BOUND_YEAR <= y <= UPPER_BOUND_YEAR]

    if not relevant_years:
        raise RuntimeError("No data points fall within the requested time window.")

    # Step 4 – fetch amounts
    additions_amounts = [get_metric_amount(year, TARGET_METRIC) for year in relevant_years]

    # Step 5 – average (the question expects an *integer* value)
    avg_value = compute_average(additions_amounts)
    return int(avg_value)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute average additions (augmented plan)")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = solve()

    Path(args.output).write_text(str(answer), encoding="utf-8")


if __name__ == "__main__":
    main()