import argparse
import re

def extract_numbers_from_table(table_str):
    """Extract 2017 and 2016 figures for the row that starts with 'total deposits'.
    Returns (val_2017, val_2016) as floats (in millions)."""
    lines = table_str.strip().split("\n")
    target_line = None
    for line in lines:
        if line.lower().startswith("|total deposits"):
            target_line = line
            break
    if target_line is None:
        raise ValueError("'total deposits' row not found in table")

    # Split by '|' and remove empty entries
    parts = [p.strip() for p in target_line.split('|') if p.strip()]
    # Expected format: ['total deposits', '$ 184896', '$ 187163', '$ 163808', '$ 170485']
    # We need the first two numeric values (2017 and 2016 in the average balance section)
    if len(parts) < 3:
        raise ValueError("Unexpected format in 'total deposits' row: " + target_line)

    # Remove $ and commas and convert to float
    def to_float(s):
        s_clean = re.sub(r'[^0-9.-]', '', s)
        return float(s_clean)

    val_2017 = to_float(parts[1])
    val_2016 = to_float(parts[2])
    return val_2017, val_2016


def calculate_percentage_change(val_2017, val_2016):
    change = (val_2017 - val_2016) / val_2016 * 100.0
    # Round to one decimal place as in the expected answer format
    return round(change, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # The provided table as a raw string (in the real environment this would come from the scenario description)
    table_str = """
|( in millions )|december 31 2017|december 31 2016|december 31 2017|2016|
|-|-|-|-|-|
|client deposits|$ 180149|$ 176693|$ 158996|$ 156029|
|wholesale cds|4747|10470|4812|14456|
|total deposits|$ 184896|$ 187163|$ 163808|$ 170485|
"""

    val_2017, val_2016 = extract_numbers_from_table(table_str)
    pct_change = calculate_percentage_change(val_2017, val_2016)
    answer = f"{pct_change}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()