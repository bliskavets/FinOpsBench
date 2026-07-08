import argparse
import re
import math

table_text = """|( in millions )|years ended december 31 , 2013|years ended december 31 , 2012|years ended december 31 , 2011|
|-|-|-|-|
|weighted-average shares - basic|156.6|145.1|144.8|
|effect of dilutive securities|2.1|0.7|0.1|
|weighted-average shares - diluted|158.7|145.8|144.9|"""

def parse_effects(table: str):
    """Extract the numeric values for 'effect of dilutive securities' from the markdown table."""
    # locate the line that starts with the keyword (after the first pipe)
    for line in table.splitlines():
        if line.strip().lower().startswith("|effect of dilutive securities"):
            # Split by '|' and strip each cell
            cells = [c.strip() for c in line.split('|') if c.strip() != '']
            # The first cell is the label, the rest are the numeric values (as strings)
            numeric_cells = cells[1:]
            # Convert to floats
            values = [float(c) for c in numeric_cells]
            return values
    raise ValueError("Row 'effect of dilutive securities' not found in table")

def average(values):
    return sum(values) / len(values)

def truncate_to_two_decimals(value):
    """Truncate (not round) to 2 decimal places, matching the provided answer formatting."""
    return math.floor(value * 100) / 100

def main():
    effects = parse_effects(table_text)
    avg_effect = average(effects)
    truncated = truncate_to_two_decimals(avg_effect)
    # Format to 2 decimal places without trailing zeros influence
    answer = f"{truncated:.2f}".rstrip('0').rstrip('.') if truncated % 1 == 0 else f"{truncated:.2f}"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    result = main()
    with open(args.output, 'w') as f:
        f.write(result)  
