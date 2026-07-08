import argparse
from typing import List

# Import the higher-level abstractions ("tools") created in step 3.  No direct SQL
# is performed here – everything goes through the sanctioned interfaces.
from tools import (
    get_all_geographic_locations,
    get_doors_for_location,
    get_total_worldwide_doors,
    compute_percentage,
)

"""correct_plan.py
===================
Implements the reference solution for the task *using only the public tools*.
The script demonstrates a short—but still multi-hop—reasoning chain:

1. Inspect the set of available geographic locations to confirm that the target
   entry ("the americas") exists.  This step is not strictly necessary for the
   numeric computation but mimics a cautious agentic approach and forces at
   least one additional tool invocation beyond the obvious two.
2. Fetch the number of doors for "the americas".
3. Fetch the worldwide total number of doors.
4. Derive the percentage via the dedicated utility.

The final answer is written to the path given via `--output`.
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="File path where the answer string will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Verify that the location we care about is indeed present.
    # ------------------------------------------------------------------
    locations: List[str] = get_all_geographic_locations()
    target_location = "the americas"
    if target_location not in locations:
        raise RuntimeError(
            f"Expected location '{target_location}' not found in the database."
        )

    # ------------------------------------------------------------------
    # 2. Retrieve the raw figures.
    # ------------------------------------------------------------------
    americas_doors = get_doors_for_location(target_location)
    total_doors = get_total_worldwide_doors()

    # ------------------------------------------------------------------
    # 3. Compute the percentage in rounded integer form.
    # ------------------------------------------------------------------
    answer = compute_percentage(americas_doors, total_doors, round_to_int=True)

    # ------------------------------------------------------------------
    # 4. Persist the result.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
