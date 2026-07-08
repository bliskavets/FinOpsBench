import argparse, re, textwrap

table_str = textwrap.dedent("""
||2004|2003|2002|
|-|-|-|-|
|investment yield after-tax|4.1% ( 4.1 % )|4.2% ( 4.2 % )|4.5% ( 4.5 % )|
|net realized capital gains ( losses ) after-tax|$ 87|$ 165|$ -44 ( 44 )|
""")

def extract_numbers_from_cell(cell: str):
    """Extract the first signed integer or float number from a table cell string."""
    # remove commas in numbers if any
    cell_clean = cell.replace(',', '')
    match = re.search(r'([-+]?[0-9]+(?:\.[0-9]+)?)', cell_clean)
    if match:
        return float(match.group(1))
    raise ValueError(f"No numeric value found in cell: {cell}")

def compute_average_net_realized_capital_gains(table_text: str) -> float:
    lines = [line.strip() for line in table_text.strip().split('\n') if line.strip()]
    # Find the row for net realized capital gains
    for line in lines:
        # Row lines in markdown table start with a pipe
        if line.lower().startswith('|net realized capital gains'):  # case-insensitive match
            # Split by '|' and ignore first empty due to leading pipe
            cells = [c.strip() for c in line.split('|')[1:]]  # skip the first empty element
            # cells now: [row name, 2004 value, 2003 value, 2002 value]
            # we need the numeric values for the years columns (positions 1,2,3 of cells)
            numeric_values = [extract_numbers_from_cell(c) for c in cells[1:4]]
            if len(numeric_values) != 3:
                raise ValueError("Expected three numeric year values for net realized capital gains")
            average = sum(numeric_values) / 3
            # round to 1 decimal as per expected answer 69.3
            return round(average, 1)
    raise ValueError("Net realized capital gains row not found in table")

def main():
    parser = argparse.ArgumentParser(description="Compute average net realized capital gains from 2002 to 2004")
    parser.add_argument('--output', required=True, help='Path to write the answer string to')
    args = parser.parse_args()

    average_value = compute_average_net_realized_capital_gains(table_str)
    with open(args.output, 'w') as f:
        f.write(str(average_value))

if __name__ == '__main__':
    main()
