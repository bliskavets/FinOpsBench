import argparse
import re

SCENARIO = r"""
hii expects to incur higher costs to complete ships currently under construction in avondale due to anticipated reductions in productivity .
...
|balance at january 1 2010|$ 0|$ 0|$ 0|
|accrual established|27|39|66|
|payments|0|0|0|
|adjustments|0|0|0|
|balance at december 31 2010|$ 27|$ 39|$ 66|
|accrual established|0|0|0|
|payments|-24 ( 24 )|-36 ( 36 )|-60 ( 60 )|
|adjustments|47|-3 ( 3 )|44|
|balance at december 31 2011|$ 50|$ 0|$ 50|
----
"""

def parse_table_rows(text):
    """Return list of tuples (row_name, emp_comp_value) from markdown table embedded in text."""
    # find all markdown rows that start with '|'
    rows = [line for line in text.splitlines() if line.startswith('|')]
    header_found = False
    parsed = []
    for line in rows:
        # ignore the header separator line with dashes
        if re.match(r"\|[- ]+\|", line):
            continue
        parts = [p.strip() for p in line.strip('|').split('|')]
        if not header_found:
            # first row is header; skip it but mark header parsed
            header_found = True
            continue
        if len(parts) < 2:
            continue
        row_name, emp_value = parts[0], parts[1]
        parsed.append((row_name.lower(), emp_value))
    return parsed

def clean_value(val_str):
    """Convert a cell string like '$ 27' or '-24 ( 24 )' to integer."""
    # Remove dollar sign, parentheses and spaces except minus sign
    val = re.sub(r'[\$()]', '', val_str)
    val = val.replace(',', '')
    # Sometimes a string like '-24  24 ' may remain; split on spaces and take first meaningful number
    candidates = [s for s in val.strip().split() if s]
    if not candidates:
        return 0
    try:
        return int(candidates[0])
    except ValueError:
        # fallback: extract first number with regex
        m = re.search(r'-?\d+', val)
        return int(m.group()) if m else 0

def compute_net_change(rows):
    start_balance = None
    end_balance = None
    for name, val_str in rows:
        if 'balance at december 31 2010' in name:
            start_balance = clean_value(val_str)
        elif 'balance at december 31 2011' in name:
            end_balance = clean_value(val_str)
    if start_balance is None or end_balance is None:
        raise ValueError('Required balance rows not found')
    return end_balance - start_balance

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    rows = parse_table_rows(SCENARIO)
    net_change = compute_net_change(rows)
    # The expected answer should be an integer; format as string
    answer = str(net_change)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()