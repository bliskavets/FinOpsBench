import argparse
import re
import sys
from typing import Dict, List

# Hard-coded table extracted from the scenario description.  
# Storing it as a raw multi-line string so that the code "knows" nothing
# about the correct answer beforehand – it has to compute it.
TABLE_RAW = """
|in millions of dollars|2011|2012|2013|2014|2015|thereafter|
|-|-|-|-|-|-|-|
|bank|$ 35066|$ 38280|$ 8013|$ 7620|$ 6380|$ 17875|
|non-bank|15213|25950|7858|5187|3416|18381|
|parent company|21194|30004|21348|19096|12131|88171|
|total|$ 71473|$ 94234|$ 37219|$ 31903|$ 21927|$ 124427|
"""

def _clean_numeric(cell: str) -> int:
    """Turn a table cell like "$ 35,066" into an int 35066."""
    # remove anything except digits and minus sign
    cleaned = re.sub(r"[^0-9\-]", "", cell)
    if cleaned == "":  # empty cell → treat as zero
        return 0
    return int(cleaned)

def parse_table(table: str) -> Dict[str, List[int]]:
    """Parse the markdown table into a dict mapping row names to a list of ints.

    Returns
    -------
    dict
        {row_name: [values ...]}  -- the columns are ordered the same way as
        in the header (2011, 2012, ...)
    """
    lines = [ln.strip() for ln in table.strip().splitlines() if ln.strip()]

    # First non-separator line contains headers (with the leading "|" and trailing "|")
    header_parts = [p.strip() for p in lines[0].split("|") if p]
    years = header_parts[1:]  # skip the first descriptive column

    data: Dict[str, List[int]] = {}
    # Skip header (line 0) and separator line (line 1)
    for line in lines[2:]:
        parts = [p.strip() for p in line.split("|") if p]
        row_name, *cells = parts
        numeric_cells = [_clean_numeric(c) for c in cells]
        data[row_name.lower()] = numeric_cells  # store using lower-cased keys
    return years, data

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of bank obligations in 2011.")
    parser.add_argument("--output", required=True, help="Path where the answer string will be written.")
    args = parser.parse_args()

    years, table = parse_table(TABLE_RAW)

    # Identify the column index for year 2011
    try:
        col_idx_2011 = years.index("2011")
    except ValueError:
        print("Year 2011 not found in table header.", file=sys.stderr)
        sys.exit(1)

    bank_2011 = table["bank"][col_idx_2011]
    total_2011 = table["total"][col_idx_2011]

    # Compute percentage with one decimal place
    percentage = round(bank_2011 / total_2011 * 100, 1)

    answer = f"{percentage}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
