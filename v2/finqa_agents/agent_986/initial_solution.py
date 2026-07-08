import argparse, re, sys, json, csv, io, math

def parse_int(value: str) -> int:
    """Convert a string like '$ 2,500' or '2500' to int 2500."""
    value = value.strip()
    # Remove dollar signs, commas and spaces
    value = value.replace('$', '').replace(',', '').strip()
    if value == '':
        return 0
    try:
        return int(value)
    except ValueError:
        # If something weird, try float then int
        return int(float(value))


TABLE_RAW = """
|long-term debt|$ 0|$ 2500|$ 6000|$ 8500|$ 17000|
|operating leases|610|1200|1056|1855|4721|
|purchase obligations|18616|0|0|0|18616|
|other obligations|1081|248|16|3|1348|
|total|$ 20307|$ 3948|$ 7072|$ 10358|$ 41685|
"""


def load_table(raw: str):
    """Parse the pipe-delimited table into a list of rows."""
    rows = []
    for line in raw.strip().splitlines():
        # Remove leading/trailing pipes and split
        line = line.strip()
        if not line:
            continue
        if line.startswith('|'):
            line = line[1:]
        if line.endswith('|'):
            line = line[:-1]
        parts = [p.strip() for p in line.split('|')]
        rows.append(parts)
    return rows


def compute_percentage(rows):
    purchase_total = None
    overall_total = None
    for row in rows:
        category = row[0].lower()
        total_value_str = row[-1]
        if category == 'purchase obligations':
            purchase_total = parse_int(total_value_str)
        if category == 'total':
            overall_total = parse_int(total_value_str)

    if purchase_total is None or overall_total is None:
        raise ValueError("Necessary data not found in table")

    percentage = (purchase_total / overall_total) * 100
    # Round to one decimal place as appears in the expected answer.
    return round(percentage, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    rows = load_table(TABLE_RAW)
    pct = compute_percentage(rows)
    answer = f"{pct}%"

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(answer)


if __name__ == '__main__':
    main()