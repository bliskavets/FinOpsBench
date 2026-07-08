import argparse
import re

# Scenario data embedded (as would be provided in the description)
SCENARIO_TABLE = """
|for the years ended december 31 2008 2007 and 2006 ( in millions of u.s . dollars )|direct amount|ceded to other companies|assumed from other companies|net amount|percentage of amount assumed to net|
|-|-|-|-|-|-|
|2008|$ 16087|$ 6144|$ 3260|$ 13203|25% ( 25 % )|
|2007|$ 14673|$ 5834|$ 3458|$ 12297|28% ( 28 % )|
|2006|$ 13562|$ 5198|$ 3461|$ 11825|29% ( 29 % )|
"""

def parse_table(table_str):
    """Return list of dicts for each year row with numeric values cleaned."""
    rows = table_str.strip().split('\n')
    # skip header and separator rows (first two lines)
    data_rows = [r for r in rows if re.match(r"\|\d{4}\|", r)]
    parsed = []
    for row in data_rows:
        # split by | and remove empty first/last due to leading/trailing |
        parts = row.strip('|').split('|')
        year = int(parts[0].strip())
        # clean $ and commas and spaces
        direct = float(parts[1].replace('$', '').replace(',', '').strip())
        ceded = float(parts[2].replace('$', '').replace(',', '').strip())
        assumed = float(parts[3].replace('$', '').replace(',', '').strip())
        net = float(parts[4].replace('$', '').replace(',', '').strip())
        perc = parts[5].strip()
        parsed.append({
            'year': year,
            'direct': direct,
            'ceded': ceded,
            'assumed': assumed,
            'net': net,
            'percentage': perc
        })
    return parsed

def compute_ratio_for_year(data, year):
    for row in data:
        if row['year'] == year:
            ratio = row['direct'] / row['ceded']
            # Round to 2 decimals as in expected answer
            return round(ratio, 2)
    raise ValueError(f"Year {year} not found in data")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    data = parse_table(SCENARIO_TABLE)
    ratio_2008 = compute_ratio_for_year(data, 2008)

    with open(args.output, 'w') as f:
        f.write(str(ratio_2008))

if __name__ == '__main__':
    main()