import argparse
from typing import List

# Import the available tools from tools.py
from tools import (
    list_factory_store_regions,
    get_factory_store_count,
    get_total_factory_stores,
    calculate_percentage,
)


def _find_americas_region(regions: List[str]) -> str:
    """Return the exact region string from *regions* whose name contains the
    word "americas" (case-insensitive). Raises *ValueError* if no such region
    exists.
    """
    for r in regions:
        if "americas" in r.lower():
            return r
    raise ValueError("No region containing 'americas' found in region list.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute the percentage of factory stores located in the Americas.")
    parser.add_argument("--output", required=True, help="Path of the file to write the answer to.")
    args = parser.parse_args()

    # Step 1 – discover which region label corresponds to the Americas
    regions = list_factory_store_regions("2014-03-29")
    americas_region = _find_americas_region(regions)

    # Step 2 – gather the necessary numerical inputs
    americas_count = get_factory_store_count(americas_region, "2014-03-29")
    total_count = get_total_factory_stores("2014-03-29")

    # Step 3 – compute the percentage (rounded to the nearest whole number)
    answer = calculate_percentage(americas_count, total_count)

    # Step 4 – write the answer so that the evaluation harness can pick it up
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
