import argparse
import re
from typing import Dict, List

TABLE_MARKDOWN = """
||2010|2009|2008|
|-|-|-|-|
|net income ( loss ) attributable to common shareholders|$ -14108 ( 14108 )|$ -333601 ( 333601 )|$ 50408|
|less : dividends on share-based awards expected to vest|-2513 ( 2513 )|-1759 ( 1759 )|-1631 ( 1631 )|
|basic net income ( loss ) attributable to common shareholders|-16621 ( 16621 )|-335360 ( 335360 )|48777|
|noncontrolling interest in earnings of common unitholders|-|-|2640|
|diluted net income ( loss ) attributable to common shareholders|$ -16621 ( 16621 )|$ -335360 ( 335360 )|$ 51417|
|weighted average number of common shares outstanding|238920|201206|146915|
|weighted average partnership units outstanding|-|-|7619|
|other potential dilutive shares|-|-|19|
|weighted average number of common shares and potential dilutive securities|238920|201206|154553|
"""


def parse_markdown_table(md_table: str) -> Dict[str, Dict[str, str]]:
    """Parses a very simple GitHub-style markdown table into a dict.

    Returns:
        Dict where keys are row headers and values are dicts mapping column header (e.g. '2008') -> cell value (raw string).
    """
    lines = [line.strip() for line in md_table.strip().splitlines() if line.strip()]
    # first line contains column headers but first cell is empty placeholder
    header_cells = [c.strip() for c in lines[0].strip('|').split('|')]
    # Remove possible empty first header cell
    col_headers = header_cells[1:]

    table_dict = {}
    for line in lines[2:]:  # skip header and separator
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) < 2:
            continue
        row_header = cells[0].lower()
        row_values = {col_headers[i]: cells[i + 1] for i in range(len(col_headers))}
        table_dict[row_header] = row_values
    return table_dict


def clean_number(cell_value: str) -> float:
    """Cleans a cell value and converts it to float (handles $, commas, parentheses)."""
    cell_value = cell_value.strip()
    if cell_value in {'-', ''}:
        return 0.0

    # Remove dollar signs and commas
    cell_value = cell_value.replace('$', '').replace(',', '').strip()

    # Handle numbers with parentheses denoting negatives, e.g. "( 123 )" or "-123"
    negative = False
    # detect parentheses
    paren_match = re.match(r"^\(?\s*(-?\d+(?:\.\d+)?)\s*\)?$", cell_value)
    if paren_match:
        num_str = paren_match.group(1)
        if cell_value.startswith('(') and cell_value.endswith(')'):
            negative = True
    else:
        num_str = cell_value

    try:
        value = float(num_str)
    except ValueError:
        # fallback: strip non-digit chars
        num_str = re.sub(r"[^0-9.-]", "", num_str)
        value = float(num_str) if num_str else 0.0

    if negative and value > 0:
        value = -value
    return value


def compute_percentage(basic: float, diluted: float) -> str:
    """Computes basic/diluted percentage rounded to one decimal and returns string with % sign."""
    if diluted == 0:
        raise ValueError("Diluted value is zero, cannot compute percentage.")
    pct = basic / diluted * 100
    return f"{pct:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    table = parse_markdown_table(TABLE_MARKDOWN)

    # Retrieve values for 2008 row entries we need (case-insensitive lookup)
    basic_row_key = 'basic net income ( loss ) attributable to common shareholders'
    diluted_row_key = 'diluted net income ( loss ) attributable to common shareholders'

    basic_raw = table[basic_row_key]['2008']
    diluted_raw = table[diluted_row_key]['2008']

    basic_val = clean_number(basic_raw)
    diluted_val = clean_number(diluted_raw)

    answer = compute_percentage(basic_val, diluted_val)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
