import argparse
import re

def parse_table(table_str):
    """Parse markdown table into list of rows dicts"""
    lines = [l.strip() for l in table_str.strip().split("\n") if l.strip()]
    # Expect first line header, second line separator
    header_line = lines[0]
    headers = [h.strip().lower() for h in header_line.split('|') if h.strip()]
    data_lines = lines[2:]  # skip header and separator
    rows = []
    for line in data_lines:
        cells = [c.strip() for c in line.split('|') if c.strip()]
        if len(cells) != len(headers):
            continue  # malformed
        row = {headers[i]: cells[i] for i in range(len(headers))}
        rows.append(row)
    return rows


def clean_value(val):
    """Convert a table cell like '$ 129' or '129' into integer."""
    # Remove $ and commas and spaces
    return int(re.sub(r'[^0-9\-]', '', val))


def compute_difference(table_str):
    rows = parse_table(table_str)
    total_row = next((r for r in rows if r['currency'].lower().startswith('total')), None)
    if not total_row:
        raise ValueError('Total impact row not found')
    val_2015 = clean_value(total_row['2015'])
    val_2014 = clean_value(total_row['2014'])
    return val_2015 - val_2014


def main(output_path):
    table_str = """
|currency|2016|2015|2014|
|-|-|-|-|
|pound sterling|$ 47|$ 34|$ 31|
|euro|38|33|30|
|real|32|29|38|
|indian rupee|12|10|8|
|total impact|$ 129|$ 106|$ 107|
"""
    diff = compute_difference(table_str)
    with open(output_path, 'w') as f:
        f.write(str(diff))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)