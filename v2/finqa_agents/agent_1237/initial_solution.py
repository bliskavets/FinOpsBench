#!/usr/bin/env python3
"""
initial_solution.py

Reads the scenario/table that appears in the problem description, extracts the
numeric values for "professional fees" and "other" from the table, computes the
ratio (professional fees / other fees), rounds it to one decimal place and
writes it to the file supplied via the --output CLI argument.

This script DOES NOT hard-code the correct answer – it derives it from the
values present in the table embedded below.
"""

import argparse
import re

# ---------------------------------------------------------------------------
# The scenario table as provided in the prompt.  In a real setting the agent
# will not be shown the table directly, but for the purpose of constructing
# the reference solution we embed it here so that the computation is fully
# reproducible and transparent.
# ---------------------------------------------------------------------------
SCENARIO_TABLE = """
||december 31 2013|
|-|-|
|labor-related deemed claim ( 1 )|$ 1733|
|aircraft and facility financing renegotiations and rejections ( 2 ) ( 3 )|320|
|fair value of conversion discount ( 4 )|218|
|professional fees|199|
|other|170|
|total reorganization items net|$ 2640|
"""


def _parse_table(table_text: str):
    """Parse the markdown-like table and return a mapping from row label to value."""
    data = {}
    # Split into lines, ignore header separators.
    for line in table_text.strip().splitlines():
        line = line.strip()
        # We are interested only in the lines that start with a table cell marker
        if not line.startswith("|"):
            continue
        # Skip header separator row
        if line.startswith("|-"):
            continue
        # Remove the starting and ending pipe then split on "|"
        parts = [p.strip() for p in line.strip("|\n").split("|")]
        if len(parts) < 2:
            continue
        label, value = parts[0], parts[1]
        # Clean the numeric value – remove $ and commas and spaces
        value_clean = re.sub(r"[^0-9.\-]", "", value)
        if value_clean == "":
            continue
        try:
            numeric_value = float(value_clean)
        except ValueError:
            continue
        data[label.lower()] = numeric_value
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    table_dict = _parse_table(SCENARIO_TABLE)

    # Extract the needed values (case insensitive match).
    prof_fees = table_dict.get("professional fees")
    other_fees = table_dict.get("other")

    if prof_fees is None or other_fees is None:
        raise ValueError("Unable to locate required rows in the table text.")

    ratio = prof_fees / other_fees
    # As the official answer is given to one decimal place, round accordingly.
    ratio_rounded = round(ratio, 1)

    with open(args.output, "w", encoding="utf-8") as f_out:
        # Convert to string exactly as expected (e.g., "1.2")
        f_out.write(str(ratio_rounded))


if __name__ == "__main__":
    main()
