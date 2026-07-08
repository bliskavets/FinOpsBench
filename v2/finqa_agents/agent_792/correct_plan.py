#!/usr/bin/env python
"""
correct_plan.py
Step 4 – reference implementation that solves the task **using only the
public tools defined in tools.py**.  It demonstrates the shortest
multi-hop chain required to obtain the answer.

The script
  1. Retrieves the list of properties classified as SG&A.
  2. Queries each property for its square footage.
  3. Sums the values and writes the total to the file supplied via
     `--output`.

Usage example:
    python correct_plan.py --output answer.txt
"""
import argparse
from pathlib import Path

from tools import list_properties_by_classification, get_square_footage

# ---------------------------------------------------------------------------
# Core logic – expressed exclusively via tool calls
# ---------------------------------------------------------------------------

def compute_total_sga_sqft() -> int:
    """Compute the total square footage of properties charged to SG&A."""
    total = 0
    # 1) Obtain the relevant properties via the high-level tool
    sga_properties = list_properties_by_classification("SG&A")

    # 2) Hop through each property and fetch its square footage
    for prop in sga_properties:
        sqft = get_square_footage(prop)
        total += sqft

    return total


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Calculate SG&A square footage using provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    result = compute_total_sga_sqft()

    # Write the plain integer answer
    Path(args.output).write_text(str(result))


if __name__ == "__main__":
    main()
