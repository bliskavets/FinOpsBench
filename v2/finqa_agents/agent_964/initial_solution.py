import argparse
import re

TABLE_STR = """|type of property|noi ( 1 )|percentage of noi|number of properties|
|triple-net|$ 967084|43.3% ( 43.3 % )|573|
|seniors housing operating|880026|39.5% ( 39.5 % )|443|
|outpatient medical|384068|17.2% ( 17.2 % )|270|
|totals|$ 2231178|100.0% ( 100.0 % )|1286|"""

def parse_table(table_markdown: str):
    """Parse the markdown table and return a list of dictionaries for each row."""
    rows = [row for row in table_markdown.strip().split('\n') if row.startswith('|')]
    header = [h.strip() for h in rows[0].strip('|').split('|')]
    data_rows = rows[1:]  # skip header
    parsed = []
    for r in data_rows:
        cols = [c.strip() for c in r.strip('|').split('|')]
        entry = {header[i]: cols[i] for i in range(len(header))}
        parsed.append(entry)
    return parsed

def extract_numbers(rows):
    """Extract numeric values for seniors housing operating and totals."""
    total_props = None
    senior_props = None
    for row in rows:
        type_prop = row['type of property'].lower()
        num_prop_raw = row['number of properties']
        # remove commas and any non-digit characters
        num_prop = int(re.sub(r'[^0-9]', '', num_prop_raw))
        if 'totals' in type_prop:
            total_props = num_prop
        elif 'seniors housing operating' in type_prop:
            senior_props = num_prop
    return senior_props, total_props

def calculate_percentage(part, whole, decimals=1):
    percentage = round(part / whole * 100, decimals)
    return f"{percentage}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    rows = parse_table(TABLE_STR)
    senior_props, total_props = extract_numbers(rows)

    if senior_props is None or total_props is None or total_props == 0:
        raise ValueError("Could not extract necessary numbers from the table.")

    answer = calculate_percentage(senior_props, total_props, decimals=1)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()