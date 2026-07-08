import argparse
from tools_augmented import (
    find_metric_ids_by_keyword,
    get_metric_value,
    calculate_growth_rate,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute growth rate for weighted-average fair value of options granted in 2009 using augmented tool set."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the answer should be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP-1  Locate the correct metric_id via a keyword search.
    # ------------------------------------------------------------------
    #   We do NOT hard-code the identifier ("fair_value").
    #   Instead we search metric descriptions that mention the words
    #   "fair value" which should return ["fair_value"] among possibly
    #   others if the DB grows in the future.
    # ------------------------------------------------------------------
    candidate_ids = find_metric_ids_by_keyword("fair value")
    if not candidate_ids:
        raise RuntimeError("Could not find any metric related to fair value.")

    # choose the first hit – in our dataset that is the unique correct one.
    metric_id = candidate_ids[0]

    # ------------------------------------------------------------------
    # STEP-2  Fetch the values for 2008 (previous) and 2009 (current).
    # ------------------------------------------------------------------
    value_2009 = get_metric_value(metric_id, 2009)
    value_2008 = get_metric_value(metric_id, 2008)

    # ------------------------------------------------------------------
    # STEP-3  Compute year-over-year growth percentage.
    # ------------------------------------------------------------------
    growth_rate = calculate_growth_rate(current_value=value_2009, previous_value=value_2008)

    # ------------------------------------------------------------------
    # STEP-4  Format and persist the answer.
    # ------------------------------------------------------------------
    answer = f"{growth_rate}%"  # e.g., "-44.9%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
