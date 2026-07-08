import argparse
import re

table_str = """||2007|2006|2005|
|-|-|-|-|
|changes in fair value of derivatives|$ -1 ( 1 )|$ 11|$ 7|
|adjustment for net ( losses ) /gains realized and included in net income|-2 ( 2 )|-12 ( 12 )|1|
|change in unrealized gains on derivative instruments|$ -3 ( 3 )|$ -1 ( 1 )|$ 8|"""

def extract_numeric(cell: str) -> int:
    """Extract the first integer (with sign) from a cell like '$ -3 ( 3 )'."""
    match = re.search(r"[-]?\d+", cell)
    if not match:
        raise ValueError(f"No numeric value found in cell: {cell}")
    return int(match.group())

def compute_change_in_unrealized_gains(table: str) -> int:
    """Compute absolute change between 2006 and 2007 for the specified row."""
    # Find the row for 'change in unrealized gains on derivative instruments'
    target_row = None
    for line in table.splitlines():
        if line.lower().startswith("|change in unrealized gains on derivative instruments"):
            target_row = line
            break
    if target_row is None:
        raise ValueError("Target row not found in the table.")

    # Clean leading/trailing pipe and split into cells
    cells = [c.strip() for c in target_row.strip('|').split('|')]
    if len(cells) < 4:
        raise ValueError("Unexpected table format for the target row.")

    value_2007 = extract_numeric(cells[1])  # first numeric cell after descriptor
    value_2006 = extract_numeric(cells[2])

    # Absolute difference between 2007 and 2006 values
    return abs(value_2007 - value_2006)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    result = compute_change_in_unrealized_gains(table_str)

    with open(args.output, 'w') as f:
        f.write(str(result))

if __name__ == "__main__":
    main()