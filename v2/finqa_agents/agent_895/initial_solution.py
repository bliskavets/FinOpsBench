import argparse
import re

TABLE_STR = """
|period|total number of shares purchased|average price paid per share|total number of shares purchased as part of publicly announced program ( a )|amount available for future share repurchases under the program ( b ) ( in millions )|
|-|-|-|-|-|
|october 1 2012 2013 october 28 2012|842445|$ 93.38|842445|$ 2522|
|october 29 2012 2013 november 25 2012|872973|90.86|872973|2443|
|november 26 2012 2013 december 31 2012|1395288|92.02|1395288|2315|
|total|3110706|$ 92.07|3110706|$ 2315|
"""

def parse_table(table_str):
    """Parse the markdown table into list of dicts"""
    lines = [l.strip() for l in table_str.strip().splitlines() if l.strip()]
    # header line starts with |period|
    header_line = None
    start_idx = None
    for i, line in enumerate(lines):
        if line.lower().startswith('|period|'):
            header_line = line
            start_idx = i + 2  # skip separator line also
            break
    if header_line is None:
        raise ValueError("Header not found in table string")
    headers = [h.strip() for h in header_line.strip('|').split('|')]
    rows = []
    for line in lines[start_idx:]:
        if line.startswith('|'):
            cells = [c.strip() for c in line.strip('|').split('|')]
            if len(cells) != len(headers):
                # might be last line without ending |
                continue
            row = {h: c for h, c in zip(headers, cells)}
            rows.append(row)
    return rows

def clean_number(num_str):
    """Convert number string with possible $, commas to float"""
    num_str = num_str.replace('$', '').replace(',', '').strip()
    return float(num_str)

def main(output_path):
    rows = parse_table(TABLE_STR)
    # identify the row that covers December 2012 but is not the total row
    target_rows = [r for r in rows if 'december' in r['period'].lower() and 'total' not in r['period'].lower()]
    if not target_rows:
        raise ValueError("Could not find December 2012 period in table")
    # Problem context implies only one row matches
    row = target_rows[0]
    shares = int(clean_number(row['total number of shares purchased']))
    price = clean_number(row['average price paid per share'])
    total_value_millions = shares * price / 1_000_000
    answer = round(total_value_millions, 1)  # as in provided correct answer 128.4
    # write answer
    with open(output_path, 'w') as f:
        f.write(str(answer))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
