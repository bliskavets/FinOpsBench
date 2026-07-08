import argparse
import re
import sys


def clean_number(num_str: str) -> float:
    """Convert a table cell value to float, stripping %, parentheses and spaces."""
    # remove percentage sign
    num_str = num_str.replace('%', '')
    # remove anything inside parentheses
    num_str = re.sub(r'\([^)]*\)', '', num_str)
    # remove any remaining non numeric chars except minus and dot
    num_str = re.sub(r'[^0-9.\-]', '', num_str)
    if num_str == '' or num_str == '-':
        raise ValueError(f"Unable to parse number from string: '{num_str}'")
    return float(num_str)


def extract_values(table_str: str):
    target_row = None
    for line in table_str.splitlines():
        if 'effects of foreign operations' in line.lower():
            target_row = line
            break
    if target_row is None:
        raise ValueError('Target row not found in the table.')

    # Split by '|' and remove empty strings
    parts = [p.strip() for p in target_row.split('|') if p.strip()]
    # Expected: [description, 2006, 2005, 2004]
    if len(parts) < 4:
        raise ValueError('Malformed target row.')

    value_2006 = clean_number(parts[1])
    value_2004 = clean_number(parts[3])
    return value_2006, value_2004


def calculate_percentage_increase(new_val: float, old_val: float) -> float:
    return ((new_val - old_val) / abs(old_val)) * 100


def main():
    parser = argparse.ArgumentParser(description="Compute percentage increase from 2004 to 2006.")
    parser.add_argument('--output', required=True, help='Path to output file where answer will be written')
    args = parser.parse_args()

    # Embedded table from the scenario
    table_str = """
    ||2006|2005|2004|
    |-| -|-|-|
    |statutory u.s . income tax rate|35.0% ( 35.0 % )|35.0% ( 35.0 % )|35.0% ( 35.0 % )|
    |effects of foreign operations including foreign tax credits|9.9|-0.8 ( 0.8 )|0.5|
    |state and local income taxes net of federal income tax effects|1.9|2.5|1.6|
    |other tax effects|-2.0 ( 2.0 )|-0.4 ( 0.4 )|-0.9 ( 0.9 )|
    |effective income tax rate for continuing operations|44.8% ( 44.8 % )|36.3% ( 36.3 % )|36.2% ( 36.2 % )|
    """

    v2006, v2004 = extract_values(table_str)
    pct_increase = calculate_percentage_increase(v2006, v2004)

    # Format as integer percentage with no decimals if whole number
    if pct_increase.is_integer():
        answer = f"{int(pct_increase)}%"
    else:
        answer = f"{pct_increase:.2f}%"

    # Write to output file
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
