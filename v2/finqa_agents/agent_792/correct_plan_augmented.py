#!/usr/bin/env python
"""
correct_plan_augmented.py
Step 7 – reference implementation that solves the task *with the
augmented tool-set* contained in **tools_augmented.py**.

Required reasoning chain (multi-hop):
    1. Obtain the list of properties that fall under the “SG&A”
       accounting classification.
    2. For every such property, list all of its constituent buildings.
    3. For every building, retrieve its individual square footage.
    4. Accumulate the numbers to produce the final answer.

The known correct total is 300 000, but the script derives it
programmatically (no hard-coding).

Usage example
-------------
    python correct_plan_augmented.py --output answer.txt
"""
from __future__ import annotations

import argparse
from pathlib import Path

from tools_augmented import (
    get_properties_for_accounting_classification,
    list_buildings_for_property,
    get_square_footage_for_building,
)

###############################################################################
# Core logic expressed solely through tool calls
###############################################################################

def compute_total_sga_square_footage() -> int:
    """Return the total square footage for all properties whose
    accounting classification is SG&A.
    """
    total = 0

    # Hop 1 – discover relevant properties
    sga_properties = get_properties_for_accounting_classification("SG&A")

    # Hop 2 – iterate over each property to gather building-level details
    for prop in sga_properties:
        building_labels = list_buildings_for_property(prop)

        # Hop 3 – fetch square footage per building and accumulate
        for label in building_labels:
            sqft = get_square_footage_for_building(prop, label)
            total += sqft

    return total

###############################################################################
# CLI wrapper
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Compute total SG&A square footage using augmented tools.")
    parser.add_argument("--output", required=True, help="File where the computed answer will be written")
    args = parser.parse_args()

    result = compute_total_sga_square_footage()

    # Write the result as a plain integer string
    Path(args.output).write_text(str(result))


if __name__ == "__main__":
    main()
