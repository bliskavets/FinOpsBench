import argparse
import re
import sys
from textwrap import dedent

TABLE_TEXT = dedent("""
|years ended december 31,|2011|2010|2009|
|-|-|-|-|
|revenue|$ 4501|$ 2111|$ 1267|
|operating income|448|234|203|
|operating margin|10.0% ( 10.0 % )|11.1% ( 11.1 % )|16.0% ( 16.0 % )|
""")

def extract_revenues(table_text: str):
    """Parse the markdown table and return revenues for 2011 and 2010 as integers."""
    # Find the line that starts with |revenue|
    for line in table_text.splitlines():
        if line.strip().lower().startswith('|revenue'):
            # split by '|' keeping non-empty cells
            cells = [c.strip() for c in line.split('|') if c.strip()]
            # Expected order now: ["revenue", "$ 4501", "$ 2111", "$ 1267"]
            if len(cells) < 3:
                raise ValueError("Revenue row does not have enough columns: " + str(cells))
            # remove any non-digit characters except minus and decimal
            def to_int(cell):
                num_str = re.sub(r'[^0-9.-]', '', cell)
                return int(float(num_str))
            rev_2011 = to_int(cells[1])
            rev_2010 = to_int(cells[2])
            return rev_2011, rev_2010
    raise ValueError("Revenue row not found in table")

def compute_percentage_increase(new, old):
    return (new - old) / old * 100.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    rev_2011, rev_2010 = extract_revenues(TABLE_TEXT)
    pct_increase = compute_percentage_increase(rev_2011, rev_2010)
    # Round to nearest whole number as in the provided answer format
    pct_rounded = round(pct_increase)
    answer = f"{pct_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()