import argparse
from tools_augmented import (
    get_metric_id,
    get_year_id,
    get_metric_value_by_ids,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage change in fair value per share between 2012 and 2013 using augmented toolset."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – resolve the identifiers needed for the lookup.
    # ------------------------------------------------------------------
    metric_id = get_metric_id("fair_value_per_share")
    year_2012_id = get_year_id(2012)
    year_2013_id = get_year_id(2013)

    # ------------------------------------------------------------------
    # STEP 2 – retrieve the numeric metric values through the junction table.
    # ------------------------------------------------------------------
    value_2012 = get_metric_value_by_ids(year_2012_id, metric_id)
    value_2013 = get_metric_value_by_ids(year_2013_id, metric_id)

    # ------------------------------------------------------------------
    # STEP 3 – compute the percentage change (2012 → 2013).
    # ------------------------------------------------------------------
    answer = calculate_percentage_change(value_2012, value_2013)

    # ------------------------------------------------------------------
    # STEP 4 – persist the result for the evaluator.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
