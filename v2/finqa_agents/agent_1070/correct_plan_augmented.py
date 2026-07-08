import argparse
from typing import List

# Import the higher-level helper functions ("tools") that wrap the augmented
# database.  No direct SQL is used here – everything goes through these public
# abstractions so that the reasoning chain mirrors what an LLM agent will have
# to perform.
from tools_augmented import (
    list_all_continents,
    list_metrics,
    get_metric_for_continent_and_year,
    get_worldwide_total_for_year,
    calculate_percentage,
)

"""correct_plan_augmented.py
================================
Reference implementation that solves the task *using only the public tools that
operate on the augmented database*.

Multi-hop reasoning steps mirrored here (and expected from an agent):
1. Inspect the list of continents to discover the canonical spelling
   ("The Americas").  Abort if it is missing (sanity check).
2. Inspect the list of metrics to verify that "doors" is among them.
3. Retrieve the number of doors for The Americas for fiscal-year 2012.
4. Retrieve the worldwide total number of doors for fiscal-year 2012.
5. Convert the raw figures into a percentage string rounded to the nearest
   integer.
6. Persist the answer to the path provided via --output.
"""


TARGET_CONTINENT = "The Americas"
TARGET_METRIC = "doors"
TARGET_YEAR = 2012


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="File path where the answer will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Verify that the target continent exists.
    # ------------------------------------------------------------------
    continents: List[str] = list_all_continents()
    if TARGET_CONTINENT not in continents:
        raise RuntimeError(f"Continent '{TARGET_CONTINENT}' not found in DB; available: {continents}")

    # ------------------------------------------------------------------
    # 2. Ensure that the desired metric ('doors') is present so that later
    #    calls do not fail silently if the schema changed.
    # ------------------------------------------------------------------
    metrics: List[str] = list_metrics()
    if TARGET_METRIC not in metrics:
        raise RuntimeError(f"Metric '{TARGET_METRIC}' not present in DB; available: {metrics}")

    # ------------------------------------------------------------------
    # 3. Fetch the raw numbers.
    # ------------------------------------------------------------------
    americas_doors = get_metric_for_continent_and_year(TARGET_CONTINENT, TARGET_YEAR, TARGET_METRIC)
    total_doors = get_worldwide_total_for_year(TARGET_YEAR, TARGET_METRIC)

    # ------------------------------------------------------------------
    # 4. Compute the percentage (rounded to integer).
    # ------------------------------------------------------------------
    answer: str = calculate_percentage(americas_doors, total_doors, decimals=0)

    # ------------------------------------------------------------------
    # 5. Write the answer to disk.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()