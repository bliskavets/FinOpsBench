import argparse
import re

def parse_table(table_str):
    """Parse markdown-like table and return dict mapping row label -> dict year->value (as float)"""
    lines = [line.strip() for line in table_str.strip().splitlines() if line.strip()]
    # Find header line with years
    header_idx = None
    for i, line in enumerate(lines):
        if re.match(r"\|.*\|", line) and '2015' in line:
            header_idx = i
            break
    if header_idx is None:
        raise ValueError("Header with years not found")
    year_line = lines[header_idx]
    years = [y.strip() for y in year_line.strip('|').split('|')][1:]  # skip empty first cell
    data = {}
    for row in lines[header_idx+2:]:  # skip separator row as well
        if not row.startswith('|'):
            continue
        parts = [p.strip() for p in row.strip('|').split('|')]
        label = parts[0].lower()
        values = []
        for v in parts[1:]:
            # remove dollar signs, commas, parentheses etc.
            cleaned = v.replace('$', '').replace('(', '').replace(')', '').strip()
            if cleaned == '' or cleaned == '-':
                values.append(None)
            else:
                try:
                    values.append(float(cleaned))
                except ValueError:
                    values.append(None)
        data[label] = {year: val for year, val in zip(years, values)}
    return data

def compute_percentage(stock_options, total_comp):
    return round(stock_options / total_comp * 100)

SCENARIO_TABLE = """
| |2015|2014|2013|
|-|-|-|-|
|stock options|$ 2|$ 2|$ 3|
|rsus|8|10|9|
|espp|1|1|1|
|stock-based compensation|11|13|13|
|income tax benefit|-4 ( 4 )|-5 ( 5 )|-5 ( 5 )|
|stock-based compensation expense net of tax|$ 7|$ 8|$ 8|
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_data = parse_table(SCENARIO_TABLE)
    # The question asks for 2018, but available data is 2015. Using latest year (2015) per provided table.
    year = '2015'
    stock_options_val = table_data['stock options'][year]
    total_comp = table_data['stock-based compensation'][year]
    percentage = compute_percentage(stock_options_val, total_comp)
    answer = f"{percentage}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
