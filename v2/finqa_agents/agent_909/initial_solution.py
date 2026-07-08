import argparse
import re
from decimal import Decimal, ROUND_HALF_UP


def parse_table_markdown(markdown: str):
    """Parse the simple markdown table and return list of dict rows"""
    lines = [ln.strip() for ln in markdown.strip().splitlines() if ln.strip()]
    # discard the header separator line (second line with dashes)
    header_line = lines[0]
    headers = [h.strip() for h in header_line.split('|')[1:-1]]

    data_rows = []
    for ln in lines[2:]:  # skip header and separator
        if not ln.startswith('|'):
            continue
        parts = [c.strip() for c in ln.split('|')[1:-1]]
        if len(parts) != len(headers):
            # skip malformed line
            continue
        data_rows.append(dict(zip(headers, parts)))
    return data_rows


def clean_int(value: str):
    """Convert a string like '5,506,400' or '5506400' to int"""
    return int(value.replace(',', '').replace(' ', ''))


def clean_price(value: str):
    """Convert a price string like '$ 21.16' to Decimal"""
    # remove dollar sign and spaces
    value = value.replace('$', '').strip()
    return Decimal(value)


def calculate_value(row):
    shares = clean_int(row['( a ) total number of shares purchased ( 2 )'])
    price = clean_price(row['( b ) average price paid per share ( 2 ) ( 3 )'])
    value = (Decimal(shares) * price).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    return int(value)


def main(output_path: str):
    table_markdown = """
|period|( a ) total number of shares purchased ( 2 )|( b ) average price paid per share ( 2 ) ( 3 )|( c ) total number of shares purchased as part of publicly announced plans or programs ( 1 )|( d ) maximum number ( or approximate dollar value ) of shares that may yet be purchased under the plans or programs ( 1 )|
|-|-|-|-|-|
|10/2/05 to 10/29/05|5506400|$ 21.16|5506400|$ 3367111278|
|10/30/05 to 11/26/05|4968768|$ 22.59|4947700|$ 3257373024|
|11/27/05 to 12/31/05|5824970|$ 23.26|5503500|$ 3128512934|
|total|16300138|$ 22.26|15957600||
"""

    rows = parse_table_markdown(table_markdown)
    # Find the row for the required period
    target_period = "10/2/05 to 10/29/05"
    target_row = next((r for r in rows if r['period'] == target_period), None)
    if target_row is None:
        raise ValueError(f"Period '{target_period}' not found in table")

    estimated_value = calculate_value(target_row)

    with open(output_path, 'w') as f:
        f.write(str(estimated_value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()
    main(args.output)
