import re, argparse, json, sys, os

def parse_percentage(value_str: str) -> float:
    """Extract the first number that appears before a % sign in the string."""
    match = re.search(r"(-?\d+(?:\.\d+)?)\s*%", value_str)
    if not match:
        raise ValueError(f"No percentage found in '{value_str}'")
    return float(match.group(1))


def compute_change(table_str: str, item_name: str,
                   col_2014_2013: str, col_2013_2012: str) -> float:
    """Compute the change in percentage points for the given item between two columns."""
    # Split table into lines, ignore header lines until we hit the row of interest
    lines = [line.strip() for line in table_str.strip().split('\n') if line.strip()]

    header_line = None
    rows_start_idx = None
    for idx, line in enumerate(lines):
        if line.startswith('|') and line.endswith('|'):
            header_line = line
            rows_start_idx = idx + 2  # skip header separator as well (|--|--|)
            break
    if header_line is None:
        raise ValueError("Table header not found")

    # Build a simple list of column titles based on the header
    header_cells = [cell.strip() for cell in header_line.split('|')[1:-1]]

    try:
        col1_idx = header_cells.index(col_2014_2013)
        col2_idx = header_cells.index(col_2013_2012)
    except ValueError as e:
        raise ValueError("Required columns not found in header") from e

    # Iterate over rows to find the item
    for line in lines[rows_start_idx:]:
        if not line.startswith('|') or not line.endswith('|'):
            continue
        cells = [cell.strip() for cell in line.split('|')[1:-1]]
        if len(cells) < max(col1_idx, col2_idx) + 1:
            continue
        row_name = cells[0].lower()
        if row_name == item_name.lower():
            val1_str = cells[col1_idx]
            val2_str = cells[col2_idx]
            val1 = parse_percentage(val1_str)
            val2 = parse_percentage(val2_str)
            return val1 - val2
    raise ValueError(f"Row for item '{item_name}' not found")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The markdown table from the scenario description
    table_markdown = """
||% (  % ) change2014-2013|% (  % ) change2013-2012|
|-|-|-|
|data center cost|10% ( 10 % )|11% ( 11 % )|
|compensation cost and related benefits associated with headcount|4|5|
|depreciation expense|3|3|
|royalty cost|3|4|
|amortization of purchased intangibles|2014|4|
|various individually insignificant items|1|2014|
|total change|21% ( 21 % )|27% ( 27 % )|
"""

    change = compute_change(
        table_markdown,
        item_name="data center cost",
        col_2014_2013="% (  % ) change2014-2013",
        col_2013_2012="% (  % ) change2013-2012"
    )

    # Since the task seems to expect an integer difference
    if change.is_integer():
        answer = str(int(change))
    else:
        answer = str(change)

    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == '__main__':
    main()