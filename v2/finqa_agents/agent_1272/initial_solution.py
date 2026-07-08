import argparse
import re

def parse_table(table_str):
    """Parses a Markdown style table and returns a dict mapping the first column
    (stripped and lowered) to the numeric value (float). The table may contain
    extra characters like '$', commas or parenthesis which will be ignored.
    """
    records = {}
    # keep only lines that look like table rows starting with a pipe
    for line in table_str.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue
        # split by '|' and remove empty first/last due to leading/trailing pipe
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if len(parts) != 2:
            continue  # header separator like |-|-
        key, raw_value = parts
        # Remove $ , and spaces
        cleaned = raw_value.replace('$', '').replace(',', '').replace(' ', '')
        # Handle values that may contain parentheses with duplicates ( e.g. -220883 ( 220883 ) )
        # We only want the first number before any space or parenthesis
        match = re.match(r'(-?\d+)', cleaned)
        if not match:
            continue
        value = float(match.group(1))
        records[key.lower()] = value
    return records


def compute_percentage(records, year_key='2019', total_key='total minimum lease payments'):
    if year_key.lower() not in records or total_key.lower() not in records:
        raise ValueError("Required keys not found in the table records")
    year_amount = records[year_key.lower()]
    total_amount = records[total_key.lower()]
    if total_amount == 0:
        raise ZeroDivisionError("Total amount is zero, cannot compute percentage")
    percentage = (year_amount / total_amount) * 100
    # Round to nearest integer per the expected answer format
    rounded = round(percentage)
    return f"{rounded}%"


TABLE_STR = """
|2015|$ 77089|
|-|-|
|2016|76809|
|2017|76007|
|2018|75982|
|2019|50331|
|thereafter|112000|
|total minimum lease payments|468218|
|less : amount representing lease of the orbital location and estimated executory costs ( primarily insurance and maintenance ) including profit thereon included in total minimum lease payments|-220883 ( 220883 )|
|net minimum lease payments|247335|
|less : amount representing interest|-52421 ( 52421 )|
|present value of net minimum lease payments|194914|
|less : current portion|-28378 ( 28378 )|
|long-term portion of capital lease obligations|$ 166536|
"""


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of future minimum lease payments due in 2019")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    records = parse_table(TABLE_STR)
    answer = compute_percentage(records)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()