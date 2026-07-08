import argparse, re, sys, textwrap

table_text = textwrap.dedent("""
||2007|2006|2005|
|-|-|-|-|
|net debt to net capital at the end of the year|54.6% ( 54.6 % )|49.4% ( 49.4 % )|51.5% ( 51.5 % )|
|effect of subtracting cash from debt|3.0% ( 3.0 % )|2.9% ( 2.9 % )|1.6% ( 1.6 % )|
|debt to capital at the end of the year|57.6% ( 57.6 % )|52.3% ( 52.3 % )|53.1% ( 53.1 % )|
""")

def extract_percentage(cell: str) -> float:
    """Extract the first floating percentage value from a cell string like '2.9% ( 2.9 % )'"""
    match = re.search(r"([0-9]+\.?[0-9]*)%", cell)
    if not match:
        raise ValueError(f"No percentage found in cell: {cell}")
    return float(match.group(1))

def compute_change_in_cash_to_debt_ratio(table_str: str) -> float:
    target_row_key = "effect of subtracting cash from debt"
    # Find the line that contains the target row
    for line in table_str.splitlines():
        if target_row_key in line.lower():
            # Split the markdown table row by '|'. First and last elements can be empty due to leading/trailing '|'
            parts = [p.strip() for p in line.split('|') if p.strip() != '']
            # parts layout: [row_name, 2007_val, 2006_val, 2005_val]
            if len(parts) < 4:
                raise ValueError("Unexpected row format for target row")
            val_2006 = extract_percentage(parts[2])
            val_2005 = extract_percentage(parts[3])
            return round(val_2006 - val_2005, 1)  # keep one decimal as in expected answer
    raise ValueError("Target row not found in the provided table")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    change = compute_change_in_cash_to_debt_ratio(table_text)
    # Convert to string without unnecessary decimals
    answer = str(change).rstrip('0').rstrip('.') if '.' in str(change) else str(change)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()