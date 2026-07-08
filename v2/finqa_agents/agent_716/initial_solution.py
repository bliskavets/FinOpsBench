import argparse
import re


def parse_table(table_text):
    """Parse markdown table text and return dict of year->value (int)."""
    lines = [line.strip() for line in table_text.strip().splitlines() if line.strip()]
    # Filter only lines that look like rows starting with '|'
    rows = [line for line in lines if line.startswith('|')]
    if len(rows) < 3:
        raise ValueError("Unexpected table format")
    # Skip header and separator
    data_rows = rows[2:]
    year_to_value = {}
    for row in data_rows:
        # split by '|' and strip
        parts = [cell.strip() for cell in row.split('|')[1:-1]]  # ignore first and last empty after split
        if len(parts) != 2:
            continue
        year_str, val_str = parts
        # extract year digits
        year_match = re.search(r"(20\d{2})", year_str)
        if not year_match:
            continue
        year = int(year_match.group(1))
        # extract numeric value (remove $, commas, spaces)
        val_num = float(re.sub(r'[^0-9.]', '', val_str))
        year_to_value[year] = val_num
    return year_to_value


def compute_ratio(year_to_value, year_a, year_b, precision=3):
    if year_a not in year_to_value or year_b not in year_to_value:
        raise ValueError("Year missing in table data")
    ratio = year_to_value[year_a] / year_to_value[year_b]
    return round(ratio, precision)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file to write answer')
    args = parser.parse_args()

    # The table extracted from the scenario description
    table_text = """
    |december 31 ( in millions )|1 basis point increase in jpmorgan chase 2019s credit spread|
    |-|-|
    |2010|$ 35|
    |2009|$ 39|
    """

    year_to_value = parse_table(table_text)
    ratio_2010_2009 = compute_ratio(year_to_value, 2010, 2009)

    with open(args.output, 'w') as f:
        f.write(str(ratio_2010_2009))


if __name__ == '__main__':
    main()