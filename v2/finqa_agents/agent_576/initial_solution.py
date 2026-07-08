import argparse
import re

def parse_amount(value: str) -> int:
    """Parse a monetary value like "$ 283987" into an int 283987"""
    # remove $ , commas, spaces
    cleaned = value.replace("$", "").replace(",", "").strip()
    return int(cleaned)

TABLE_TEXT = """||total|capital leases|operating leases|sponsorship licensing & other|
|-|-|-|-|-|
|2010|$ 283987|$ 7260|$ 25978|$ 250749|
|2011|146147|4455|17710|123982|
|2012|108377|3221|15358|89798|
|2013|59947|36838|10281|12828|
|2014|13998|2014|8371|5627|
|thereafter|25579|2014|22859|2720|
|total|$ 638035|$ 51774|$ 100557|$ 485704|"""

def extract_row(table_text: str, row_name: str):
    """Return list of cell strings for given row_name (first column)."""
    for line in table_text.splitlines():
        line = line.strip()
        if line.startswith(f"|{row_name}|"):
            # split by | and remove empty first and last due to leading/trailing pipes
            cells = [c.strip() for c in line.strip('|').split('|')]
            return cells
    raise ValueError(f"Row {row_name} not found")


def compute_percentage():
    row_cells = extract_row(TABLE_TEXT, '2010')
    # cells layout: ['2010','$ 283987', '$ 7260', '$ 25978', '$ 250749']
    total_val = parse_amount(row_cells[1])
    operating_val = parse_amount(row_cells[3])
    percentage = operating_val / total_val * 100
    # round to 2 decimal places like 9.15% expected
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    answer = compute_percentage()
    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()