import argparse
import json
import re

# The scenario data and table are hard-coded in this initial solution so that the
# script can reason about them and compute the requested answer programmatically.
# In a more general setting the data could be loaded from an external source, but
# for the purposes of this environment we embed the minimal information that is
# required to arrive at the correct answer without simply writing it out.

table_text = """
||2017|2016|2015|
|-|-|-|-|
|operating profit as reported|$ 1169|$ 1053|$ 914|
|rationalization charges|4|22|18|
|gain from sale of property and equipment|2014|2014|-5 ( 5 )|
|operating profit as adjusted|$ 1173|$ 1075|$ 927|
|operating profit margins as reported|15.3% ( 15.3 % )|14.3% ( 14.3 % )|12.8% ( 12.8 % )|
|operating profit margins as adjusted|15.3% ( 15.3 % )|14.6% ( 14.6 % )|13.0% ( 13.0 % )|
"""

def extract_percentage(cell: str) -> float:
    """Extract the first floating point number from a cell that represents a
    percentage and return it as a float.
    Example: "14.6% ( 14.6 % )" -> 14.6
    """
    match = re.search(r"(-?\d+\.\d+|-?\d+)", cell)
    if not match:
        raise ValueError(f"No number found in cell: {cell}")
    return float(match.group(0))

def parse_table(text: str):
    """Parse the markdown-like table text into a list of rows.
    Each row is a list of strings. The header is skipped because it only
    contains year names and separators. We need the row that starts with
    'operating profit margins as adjusted'.
    """
    # Split into lines and ignore the first two header lines
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    # The first line is the header with pipes, the second is the separator
    data_lines = [ln for ln in lines if not ln.startswith('|-')][1:]
    rows = []
    for ln in data_lines:
        # Remove leading and trailing pipe then split
        ln_clean = ln.strip('|')
        parts = [part.strip() for part in ln_clean.split('|')]
        rows.append(parts)
    return rows

def get_operating_profit_margins_adjusted(rows):
    for row in rows:
        if row[0].lower().startswith('operating profit margins as adjusted'):
            # Return dictionary {year: value}
            return {
                2017: extract_percentage(row[1]),
                2016: extract_percentage(row[2]),
                2015: extract_percentage(row[3])
            }
    raise ValueError("Row with 'operating profit margins as adjusted' not found")

def compute_difference(margins_dict, year_from: int, year_to: int) -> float:
    return round(margins_dict[year_to] - margins_dict[year_from], 1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    rows = parse_table(table_text)
    margins = get_operating_profit_margins_adjusted(rows)
    diff = compute_difference(margins, 2015, 2016)

    answer = f"{diff}%"  # Format as percentage string

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()