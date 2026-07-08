import argparse
import re

def parse_table(table_str):
    """Parses the markdown table and returns a list of rows as dicts."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # remove separator line (with ---)
    header_line = None
    rows = []
    for ln in lines:
        if ln.startswith('|') and ln.endswith('|'):
            cells = [c.strip() for c in ln[1:-1].split('|')]
            if header_line is None:
                header_line = cells  # header
            elif all(set(ch) <= {'-', ' '} for ch in ''.join(cells)):
                # separator of dashes, skip
                continue
            else:
                row = dict(zip(header_line, cells))
                rows.append(row)
    return rows


def compute_percentage(rows, company_name):
    total_capability = None
    company_capability = None
    for row in rows:
        name = row['company'].lower().strip()
        capability = float(row['owned and leased capability mw ( 1 ) total'])
        if total_capability is None and name == 'total':
            total_capability = capability
        if name == company_name.lower():
            company_capability = capability
    if total_capability is None:
        # If "total" row absent, compute total ourselves
        total_capability = sum(float(r['owned and leased capability mw ( 1 ) total']) for r in rows if r['company'].lower() != 'total')
    # Compute percentage
    percentage = company_capability / total_capability * 100
    # Round to one decimal as in example
    return round(percentage, 1)


def main(output_path):
    table_str = """
|company|owned and leased capability mw ( 1 ) total|owned and leased capability mw ( 1 ) gas/oil|owned and leased capability mw ( 1 ) nuclear|owned and leased capability mw ( 1 ) coal|owned and leased capability mw ( 1 ) hydro|
|-|-|-|-|-|-|
|entergy arkansas|4999|1883|1839|1207|70|
|entergy gulf states louisiana|3574|2240|971|363|-|
|entergy louisiana|5854|4685|1169|-|-|
|entergy mississippi|3224|2804|-|420|-|
|entergy new orleans|745|745|-|-|-|
|entergy texas|2543|2274|-|269|-|
|system energy|1139|-|1139|-|-|
|total|22078|14631|5118|2259|70|
"""
    rows = parse_table(table_str)
    percent = compute_percentage(rows, 'entergy louisiana')
    answer = f"{percent}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)