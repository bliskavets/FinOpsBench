import argparse
from tools import (
    get_leased_floor_space_by_segment,
    get_total_floor_space_by_segment,
    aggregate_sum,
    compute_percentage,
)

"""
correct_plan.py
---------------
Implements the *reference* solution that an LLM-based agent is expected to
re-discover by composing the available tools.

Strategy
========
1. Fetch leased floor-space figures by business segment.
2. Fetch total floor-space figures by business segment.
3. Aggregate both lists to obtain the corporate-wide leased and total square
   footage (in millions of sq ft).
4. Compute the percentage of leased space out of the overall total, rounded to
   the nearest whole percent (the 10-K presents whole-number percentages).
5. Write the answer as a string like "33%" to the path supplied via
   `--output`.
"""

def main():
    parser = argparse.ArgumentParser(
        description="Derive percentage of total floor space that is leased (reference solution)."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 & 2: Retrieve data via tools (abstraction over the DB)
    # ------------------------------------------------------------------
    leased_by_segment = get_leased_floor_space_by_segment()
    total_by_segment = get_total_floor_space_by_segment()

    # ------------------------------------------------------------------
    # Step 3: Aggregate leased and total values separately
    # ------------------------------------------------------------------
    leased_sum = aggregate_sum(list(leased_by_segment.values()))
    total_sum = aggregate_sum(list(total_by_segment.values()))

    # ------------------------------------------------------------------
    # Step 4: Compute leased percentage of total
    # ------------------------------------------------------------------
    leased_pct = compute_percentage(leased_sum, total_sum, rounded=True)

    answer = f"{leased_pct}%"  # Expected to be "33%"

    # ------------------------------------------------------------------
    # Step 5: Persist answer to disk so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
