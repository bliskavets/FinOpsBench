import argparse
import re

def clean_numeric(cell: str) -> float:
    """Convert a cell string like "$ 1910.7" or "-989.8 ( 989.8 )" to a float.
    For this task we only expect simple positive numbers like "6.1" or "$ 927.0".
    """
    # remove dollar signs, commas and anything inside parentheses
    cell = cell.strip()
    # Remove content in parentheses which is often a duplicate formatted value
    cell = re.sub(r"\(.*?\)", "", cell)
    # Remove $ and commas and spaces
    cell = cell.replace("$", "").replace(",", "").strip()
    # After cleaning we should have something convertible to float
    return float(cell)


def extract_proceeds_values(table_markdown: str):
    """Parse the markdown table and return the numeric values for the
    'proceeds from sales of property and equipment' row as a list of floats."""
    proceeds_row = None
    for line in table_markdown.splitlines():
        if line.lower().startswith("|proceeds from sales of property and equipment"):
            proceeds_row = line
            break
    if proceeds_row is None:
        raise ValueError("Proceeds row not found in the table.")

    # Split the row by '|' and discard the first (empty) and last (maybe empty) cells
    cells = [c.strip() for c in proceeds_row.split('|')][1:-1]
    # The first cell is the row header; the next three are 2017, 2016, 2015
    numeric_cells = cells[1:]  # skip the description cell itself
    values = [clean_numeric(c) for c in numeric_cells]
    return values


def compute_average(values):
    return round(sum(values) / len(values), 2)


def main():
    parser = argparse.ArgumentParser(description="Compute average proceeds from sales of property and equipment (2015-2017)")
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # The markdown table exactly as provided in the scenario description.
    table = """
||2017|2016|2015|
|-|-|-|-|
|cash provided by operating activities|$ 1910.7|$ 1847.8|$ 1679.7|
|purchases of property and equipment|-989.8 ( 989.8 )|-927.8 ( 927.8 )|-945.6 ( 945.6 )|
|proceeds from sales of property and equipment|6.1|9.8|21.2|
|free cash flow|$ 927.0|$ 929.8|$ 755.3|
"""

    proceeds_values = extract_proceeds_values(table)
    average_proceeds = compute_average(proceeds_values)

    with open(args.output, 'w') as f:
        f.write(str(average_proceeds))

if __name__ == '__main__':
    main()