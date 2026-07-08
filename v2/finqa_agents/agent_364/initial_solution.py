#!/usr/bin/env python
"""
Initial solution for answering the question:
"What is the difference between the statutory tax rate and the effective tax rate for international operations in 2018?"

The information is contained in the markdown table included in the scenario description.  
The row that captures the difference caused **specifically** by international operations is the row
"taxes on international operations ( 1 )".  
Therefore, to answer the question we need to extract the numeric value that appears in the 2018 column of this row.

This script parses the markdown table, extracts the required cell and writes it (as a string) to the file passed via
`--output`.
"""
import argparse
import re
from typing import Dict, List

# ---------------------------------------------------------------------------
# Raw markdown table copied from the scenario description
# ---------------------------------------------------------------------------
TABLE_MD = """
|years ended december 31|2018|2017|2016|
|-|-|-|-|
|statutory tax rate|19.0% ( 19.0 % )|19.3% ( 19.3 % )|20.0% ( 20.0 % )|
|u.s . state income taxes net of u.s . federal benefit|-0.4 ( 0.4 )|-1.5 ( 1.5 )|0.4|
|taxes on international operations ( 1 )|-7.3 ( 7.3 )|-30.3 ( 30.3 )|-12.2 ( 12.2 )|
|nondeductible expenses|2.7|3.4|1.4|
|adjustments to prior year tax requirements|0.9|2.0|-1.2 ( 1.2 )|
|adjustments to valuation allowances|3.8|-1.8 ( 1.8 )|-2.2 ( 2.2 )|
|change in uncertain tax positions|0.9|1.6|3.2|
|excess tax benefits related to shared based compensation ( 2 )|-3.6 ( 3.6 )|-8.0 ( 8.0 )|2014|
|u.s . tax reform impact ( 3 )|7.1|51.2|2014|
|loss on disposition|-10.2 ( 10.2 )|2014|2014|
|other 2014 net|-1.2 ( 1.2 )|0.6|1.2|
|effective tax rate|11.7% ( 11.7 % )|36.5% ( 36.5 % )|10.6% ( 10.6 % )|
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def parse_markdown_table(md: str) -> Dict[str, Dict[str, str]]:
    """Parse a simple GitHub-style markdown table into a nested dictionary.
    Outer keys  -> row titles (first column).
    Inner keys  -> header titles (year columns).
    Inner values-> cell contents (raw strings).
    """
    lines = [ln.strip() for ln in md.strip().splitlines() if ln.strip()]
    header_parts = [p.strip() for p in lines[0].split("|") if p.strip()]
    years = header_parts[1:]  # skip the leading label column

    table: Dict[str, Dict[str, str]] = {}
    for ln in lines[2:]:  # skip header & divider rows
        parts = [p.strip() for p in ln.split("|") if p.strip()]
        if not parts:
            continue
        row_name, *cells = parts
        table[row_name.lower()] = {yr: cell for yr, cell in zip(years, cells)}
    return table


def extract_first_number(cell: str) -> float:
    """Return the first signed floating-point number found in the cell string."""
    match = re.search(r"[-+]?\d+(?:\.\d+)?", cell.replace("%", ""))
    if not match:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return float(match.group())

# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main(output_path: str):
    table = parse_markdown_table(TABLE_MD)

    # Row that represents the difference for international operations
    row_key = "taxes on international operations ( 1 )".lower()
    cell_2018 = table[row_key]["2018"]

    value = extract_first_number(cell_2018)

    # Convert to string exactly as in the correct answer format
    answer = str(value)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution script")
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    main(args.output)
