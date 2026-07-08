import argparse
import sys

# High-level tools provided to the agent / solver
from tools_augmented import (
    resolve_metric_alias,
    get_metric_value,
    calculate_percentage_change,
)


def main(output_path: str) -> None:
    """Compute the percent change in Days of Sales Outstanding (DSO)
    from fiscal-year 2014 to 2015 using ONLY the abstractions exposed in
    tools_augmented.py.

    The logic purposefully follows a multi-hop path:
        1. Map the human alias "DSO" → canonical *metric_id*.
        2. Fetch the raw yearly values through the metric id.
        3. Apply the utility helper to derive the percentage change.
        4. Persist the final answer to *output_path* so that the evaluation
           harness can compare it with the agent’s answer later on.
    """

    # ------------------------------------------------------------------
    # 1️⃣  Alias → canonical metric_id resolution
    # ------------------------------------------------------------------
    metric_info = resolve_metric_alias("DSO")  # returns {metric_id, official_name}
    metric_id = metric_info["metric_id"]

    # ------------------------------------------------------------------
    # 2️⃣  Retrieve atomic numeric facts (values for each year)
    # ------------------------------------------------------------------
    dso_2015 = get_metric_value(metric_id, 2015)
    dso_2014 = get_metric_value(metric_id, 2014)

    # ------------------------------------------------------------------
    # 3️⃣  Derive the requested figure (percent change) in human-readable form
    # ------------------------------------------------------------------
    answer = calculate_percentage_change(dso_2015, dso_2014, decimals=1)  # e.g., "14.3%"

    # ------------------------------------------------------------------
    # 4️⃣  Persist answer
    # ------------------------------------------------------------------
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(answer)
    except OSError as err:
        print(f"[correct_plan_augmented] Unable to write answer → {output_path}: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) that calculates the percent change in DSO from 2014 to 2015."
    )
    parser.add_argument("--output", required=True, help="Where the computed answer should be written.")
    args = parser.parse_args()

    main(args.output)
