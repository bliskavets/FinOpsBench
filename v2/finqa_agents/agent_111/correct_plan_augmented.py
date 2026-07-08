import argparse

from tools_augmented import (
    get_metric_id,
    get_region_id,
    get_value_by_ids,
    compute_growth_rate,
)

def main(output_path: str):
    """Compute the growth rate of *average total short-duration advances* from
    2012 to 2013 using the **augmented** tool set.

    The calculation path purposefully chains several tools so that an agent
    needs to reason through multiple abstraction layers:
    1. Translate human-readable identifiers (metric & region) → internal IDs.
    2. Retrieve the numeric values for the two target years via the low-level
       `get_value_by_ids` helper.
    3. Feed the numbers into the standalone arithmetic helper
       `compute_growth_rate`.
    4. Format the result with one decimal place followed by a percent sign.
    """

    # Step 1 – Resolve IDs needed for DB look-ups
    metric_name = "avg_short_duration_advances"
    region_code = "TOTAL"
    metric_id = get_metric_id(metric_name)
    region_id = get_region_id(region_code)

    # Step 2 – Pull the yearly values (in millions)
    val_2012 = get_value_by_ids(metric_id, region_id, 2012)
    val_2013 = get_value_by_ids(metric_id, region_id, 2013)

    # Step 3 – Numerical calculation
    growth_pct = compute_growth_rate(val_2012, val_2013)

    # Step 4 – Persist the human-readable answer
    answer = f"{growth_pct:.1f}%"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) – growth rate computation for average total short-duration advances."
    )
    parser.add_argument("--output", required=True, help="Destination file for the computed answer.")
    args = parser.parse_args()
    main(args.output)