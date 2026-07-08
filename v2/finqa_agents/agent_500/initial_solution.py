import argparse
import re

SCENARIO_TEXT = """
non-recourse debt as of december 31 , 2010 is scheduled to reach maturity as set forth in the table below : december 31 , annual maturities ( in millions ) .

|december 31,|annual maturities ( in millions )|
|-|-|
|2011|$ 2577|
|2012|657|
|2013|953|
|2014|1839|
|2015|1138|
|thereafter|7957|
|total non-recourse debt|$ 15121|
"""

def extract_table_rows(text: str):
    """Return list of (row_header, value_str) from markdown table inside text."""
    rows = []
    inside_table = False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('|') and line.endswith('|'):
            if not inside_table:
                # first line is header
                inside_table = True
                continue  # skip header
            # skip separator row (| - | - |)
            if re.fullmatch(r"\|[- ]+\|[- ]+\|", line):
                continue
            parts = [p.strip() for p in line.strip('|').split('|')]
            if len(parts) >= 2:
                rows.append((parts[0].lower(), parts[1]))
    return rows

def parse_numeric(value_str: str) -> float:
    """Parse a numeric string possibly containing $, commas, spaces."""
    value_str = value_str.lower().replace('million', '').replace('millions', '')
    # remove anything that's not digit or dot or minus
    value_str = re.sub(r'[^0-9.+-]', '', value_str)
    if value_str == '':
        raise ValueError('Cannot parse numeric from empty string')
    return float(value_str)

def compute_current_percentage():
    rows = extract_table_rows(SCENARIO_TEXT)
    current_amount = None
    total_amount = None
    for header, value in rows:
        if header.startswith('2011'):
            current_amount = parse_numeric(value)
        elif header.startswith('total'):
            total_amount = parse_numeric(value)
    if current_amount is None or total_amount is None:
        raise ValueError('Required data not found in table')
    percentage = (current_amount / total_amount) * 100
    # round to nearest whole number as typically reported in financials
    percentage_int = round(percentage)
    return f"{percentage_int}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    answer = compute_current_percentage()
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()