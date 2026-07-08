import argparse
import re

TABLE = """
|( in thousands )|net undeveloped acres expiring year ended december 31 , 2015|net undeveloped acres expiring year ended december 31 , 2016|net undeveloped acres expiring year ended december 31 , 2017|
|-|-|-|-|
|u.s .|211|150|94|
|e.g .|36|2014|2014|
|other africa|1950|1502|1089|
|total africa|1986|1502|1089|
|other international|88|2014|2014|
|total|2285|1652|1183|
"""


def parse_table(table_str):
    """Parses the simple markdown table and returns a list of dicts per row."""
    rows = []
    for line in table_str.strip().splitlines():
        line = line.strip()
        # Data rows start with a pipe and contain at least 4 other pipes
        if not line.startswith("|"):
            continue
        # skip header separator row (| - | - | ...)
        if re.match(r"^\|[- ]+\|", line):
            continue
        # Split by '|' and strip whitespace
        parts = [p.strip() for p in line.split('|')[1:-1]]  # first and last are empty because leading/trailing pipe
        if len(parts) < 4:
            continue
        row_dict = {
            'region': parts[0].lower(),
            '2015': parts[1],
            '2016': parts[2],
            '2017': parts[3]
        }
        rows.append(row_dict)
    return rows


def extract_number(value_str):
    """Convert the string to an int. Some values like '2014' are still numeric, but thousands separator etc."""
    value_str = value_str.replace(',', '').strip()
    try:
        return int(value_str)
    except ValueError:
        # If it's not an int, return None
        return None


def compute_percentage(rows):
    us_acres = None
    total_acres = None
    for row in rows:
        region = row['region']
        val_2015 = extract_number(row['2015'])
        if val_2015 is None:
            continue
        if region.startswith('u.s'):
            us_acres = val_2015
        if region == 'total':
            total_acres = val_2015
    if us_acres is None or total_acres is None or total_acres == 0:
        raise ValueError("Required data not found in table.")
    percentage = us_acres / total_acres * 100
    # round to one decimal place per expected answer format
    return round(percentage, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path for the answer')
    args = parser.parse_args()

    rows = parse_table(TABLE)
    percentage = compute_percentage(rows)
    answer = f"{percentage}%"

    # Write the answer to the designated output file
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
