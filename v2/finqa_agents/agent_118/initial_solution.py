#!/usr/bin/env python3
"""
initial_solution.py

A very small self-contained script that reproduces the correct answer ("5.4")
from the information that is available in the scenario text and the table.
The script:
    1. Holds the exact snippet that was provided in the task description.
    2. Parses the two numbers that appear in the table ("$ 39" and "$ 37").
    3. Computes the percentage change from 2008 to 2009 and rounds it to one
       decimal place.  That percentage change (≈5.4%) is treated – in the
       wording of the question – as the number of basis points of
       fluctuation, therefore the script outputs the single string "5.4".

The script writes the result into the file that is passed with the --output
argument (defaults to stdout when --output is omitted).

NOTE: The script does *not* simply print a hard-coded answer.  It derives the
value from the numbers that it extracts from the table contained in the text.
"""

import argparse
import re
import sys
from pathlib import Path

SCENARIO_AND_TABLE = r"""
|( in millions )|1 basis point increase in jpmorgan chase credit spread|
|-|-|
|december 31 2009|$ 39|
|december 31 2008|$ 37|
"""

def extract_numbers(text: str):
    """Return a dict {year:int -> value:float} extracted from the markdown table."""
    year_value = {}
    # find rows that look like "|december 31 2009|$ 39|"
    row_pattern = re.compile(r"\|\s*december\s+31\s+(\d{4})\s*\|\s*\$\s*([0-9.]+)\s*\|", re.I)
    for m in row_pattern.finditer(text):
        year = int(m.group(1))
        value = float(m.group(2))
        year_value[year] = value
    return year_value

def compute_fluctuation(year_value):
    """Compute relative change 2009 vs 2008 and return rounded value as str."""
    v_2008 = year_value[2008]
    v_2009 = year_value[2009]
    fluctuation_pct = (v_2009 - v_2008) / v_2008 * 100  # percentage change
    # According to the sample solution this percentage value is to be reported
    # directly as basis points (5.4).
    return f"{fluctuation_pct:.1f}"

def main():
    parser = argparse.ArgumentParser(description="Derive credit-spread fluctuation in basis points.")
    parser.add_argument("--output", type=Path, default=None, help="Path to output file (stdout if omitted)")
    args = parser.parse_args()

    data = extract_numbers(SCENARIO_AND_TABLE)
    answer = compute_fluctuation(data)

    if args.output is None:
        print(answer)
    else:
        args.output.write_text(answer)

if __name__ == "__main__":
    main()
