#!/usr/bin/env python3
"""
initial_solution.py

This script derives the percentage change in the allowance for uncollectible
accounts from year-end 2003 to 2004 using the scenario description that
contains an embedded Markdown table.

It parses the table, extracts the “allowances end of year” figures for 2003 and
2004 and then computes

percentage_change = (value_2004 - value_2003) / value_2003 * 100

The resulting percentage is rounded to the nearest whole number and formatted
with the sign (e.g. "-24%"), which is written to the file provided through the
--output argument.
"""
import argparse
import re
import sys
from pathlib import Path

SCENARIO_WITH_TABLE = r"""
||2005|2004|2003|
|-|-|-|-|
|allowances beginning of year|$ 462|$ 607|$ 219|
|amounts charged to expense|80|407|472|
|write-offs of uncollectible receivables|-199 ( 199 )|-552 ( 552 )|-84 ( 84 )|
|allowances end of year|$ 343|$ 462|$ 607|
"""

def parse_currency(value: str) -> float:
    """Convert a string like "$ 462" or "462" to float 462.0"""
    value = value.strip()
    # remove dollar sign and commas and parentheses
    value = value.replace("$", "")
    value = value.replace(",", "")
    # ignore anything after a space (e.g., parentheses)
    value = value.split()[0]
    try:
        return float(value)
    except ValueError:
        raise ValueError(f"Unable to parse numeric value from '{value}'.")

def extract_allowance_values(table_str: str):
    """Return dict mapping year -> allowance end-of-year value as float."""
    allowances_row = None
    for line in table_str.splitlines():
        if line.lower().startswith("|allowances end of year"):
            allowances_row = line
            break
    if allowances_row is None:
        raise RuntimeError("Could not find 'allowances end of year' row in the table.")

    # Split markdown table row by '|', ignore the first empty element and last empty element
    parts = [p.strip() for p in allowances_row.split('|')[1:-1]]
    # parts[0] is the row label, subsequent parts correspond to years 2005, 2004, 2003 in that order.
    if len(parts) < 4:
        raise RuntimeError("Unexpected format of the allowances row.")

    years = [2005, 2004, 2003]
    values = {}
    for year, part in zip(years, parts[1:]):  # skip label
        values[year] = parse_currency(part)
    return values

def compute_percentage_change(v_2003: float, v_2004: float) -> str:
    change = (v_2004 - v_2003) / v_2003 * 100.0
    # Round to nearest whole percent as in financial reporting
    change_rounded = int(round(change))
    # include sign
    return f"{change_rounded}%" if change_rounded < 0 else f"+{change_rounded}%"

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in allowance for uncollectible accounts from 2003 to 2004.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    allowances = extract_allowance_values(SCENARIO_WITH_TABLE)

    v_2003 = allowances[2003]
    v_2004 = allowances[2004]

    result = compute_percentage_change(v_2003, v_2004)

    Path(args.output).write_text(result)

if __name__ == "__main__":
    main()
