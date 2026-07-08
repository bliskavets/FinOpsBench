import argparse
import re

# Scenario description and table as provided (truncated to keep only the table part that we need)
TABLE_MD = """
||2006|2005|2004|
|-|-|-|-|
|processing and services revenues|$ 2458777|$ 1208430|$ 892033|
|cost of revenues|1914148|904124|667078|
|gross profit|544629|304306|224955|
|selling general and administrative expenses|171106|94889|99581|
|research and development costs|70879|85702|54038|
|operating income|$ 302644|$ 123715|$ 71336|
"""


def parse_table(markdown: str):
    """Parse the simple markdown table into a dict of {row_name: [2006, 2005, 2004]}"""
    rows = {}
    for line in markdown.strip().splitlines():
        line = line.strip()
        # We only care about data lines that start with '|'
        if not line.startswith('|'):
            continue
        # Skip separator line (|-|-|-|-|)
        if re.match(r"^\|\-+\|", line):
            continue
        # Split by '|' ignoring the first empty element and the last if empty
        parts = [cell.strip() for cell in line.split('|')[1:-1]]
        if not parts:
            continue
        # Header line ("", "2006", ...) starts with empty string -> ignore
        if parts[0] == '':
            continue
        # Normal data row expected to have 4 columns: name, 2006, 2005, 2004
        if len(parts) < 4:
            continue
        name = parts[0].lower()
        # Clean numeric values: remove $ , spaces
        def clean_num(s):
            s = s.replace('$', '').replace(',', '').strip()
            return float(s) if s else None
        values = [clean_num(v) for v in parts[1:4]]
        rows[name] = values  # [2006, 2005, 2004]
    return rows


def calculate_percentage_change(value_new, value_old):
    """Return percentage change between two numbers rounded to nearest whole percent."""
    if value_old == 0:
        raise ValueError("Old value is zero; cannot compute percentage change.")
    return round((value_new - value_old) / value_old * 100)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    table_rows = parse_table(TABLE_MD)
    if 'operating income' not in table_rows:
        raise RuntimeError('Operating income row not found in the table.')

    op_income_2006, op_income_2005, _ = table_rows['operating income']
    percent_change = calculate_percentage_change(op_income_2006, op_income_2005)

    answer = f"{percent_change}%"
    with open(args.output, 'w') as f_out:
        f_out.write(answer)


if __name__ == '__main__':
    main()
