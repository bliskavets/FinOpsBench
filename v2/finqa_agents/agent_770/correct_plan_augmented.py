import argparse

# Import the richer tool-kit that works with the *augmented* database
from tools_augmented import (
    resolve_metric_id,
    resolve_segment_id,
    get_metric_value_by_ids,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(description="Derive the required answer using augmented tools.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify internal IDs we will need for later fact retrieval.
    # ------------------------------------------------------------------
    metric_name = "total operating expenses"
    segment_name = "corporate/other"

    metric_id = resolve_metric_id(metric_name)
    if metric_id is None:
        raise RuntimeError(f"Metric '{metric_name}' not found in DB")

    segment_id = resolve_segment_id(segment_name)
    if segment_id is None:
        raise RuntimeError(f"Segment '{segment_name}' not found in DB")

    # ------------------------------------------------------------------
    # 2. Pull the values for 2016 (old) and 2018 (new)
    # ------------------------------------------------------------------
    value_2016 = get_metric_value_by_ids(metric_id, segment_id, 2016)
    value_2018 = get_metric_value_by_ids(metric_id, segment_id, 2018)

    if value_2016 is None or value_2018 is None:
        raise RuntimeError("Could not retrieve one or both metric values needed for the calculation")

    # ------------------------------------------------------------------
    # 3. Compute the percentage change (new – old) / old * 100
    # ------------------------------------------------------------------
    pct_change = compute_percentage_change(old_value=value_2016, new_value=value_2018, round_to_int=True)

    # ------------------------------------------------------------------
    # 4. Format as required answer string, e.g. "-55%"
    # ------------------------------------------------------------------
    answer = f"{int(pct_change)}%"

    # ------------------------------------------------------------------
    # 5. Persist the answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
