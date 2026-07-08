import argparse
import re

TABLE_STR = """
||2005|2004|
|-|-|-|
|towers|$ 4134155|$ 2788162|
|equipment|167504|115244|
|buildings and improvements|184951|162120|
|land and improvements|215974|176937|
|construction-in-progress|36991|27866|
|total|4739575|3270329|
|less accumulated depreciation and amortization|-1279049 ( 1279049 )|-996973 ( 996973 )|
|property and equipment net|$ 3460526|$ 2273356|
"""

def extract_numbers(cell: str):
    """Return first integer found in the cell (might be negative)."""
    match = re.search(r"-?\d[\d,]*", cell)
    if not match:
        raise ValueError(f"No number found in cell: {cell}")
    # remove commas just in case
    num_str = match.group(0).replace(",", "")
    return int(num_str)

def compute_depr_amort_expense(table_str: str) -> int:
    lines = [l.strip() for l in table_str.strip().split("\n") if l.strip()]
    target_line = None
    for line in lines:
        if 'less accumulated depreciation' in line.lower():
            target_line = line
            break
    if target_line is None:
        raise ValueError("Target row not found in table.")
    # split by '|'
    parts = [p.strip() for p in target_line.split('|') if p.strip()]
    if len(parts) < 3:
        raise ValueError("Unexpected table format in target row.")
    value_2005_cell = parts[1]  # after the label, first numeric column (2005)
    value_2004_cell = parts[2]
    val_2005 = abs(extract_numbers(value_2005_cell))
    val_2004 = abs(extract_numbers(value_2004_cell))
    expense = val_2005 - val_2004
    return expense

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    expense_2005 = compute_depr_amort_expense(TABLE_STR)

    # write answer as string
    with open(args.output, 'w') as f:
        f.write(str(expense_2005))

if __name__ == '__main__':
    main()
