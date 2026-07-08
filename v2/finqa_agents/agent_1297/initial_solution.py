import argparse
import re


def parse_value(value_str: str) -> float:
    """Convert a value like "$ 3.27" or "( $ 0.01 )" to float, with parentheses meaning negative."""
    # remove whitespace at ends
    s = value_str.strip()
    # detect negative represented by parentheses
    negative = False
    if s.startswith('(') and s.endswith(')'):
        negative = True
        s = s[1:-1].strip()
    # remove $ and spaces/commas
    s = s.replace('$', '').replace(',', '').strip()
    try:
        val = float(s)
    except ValueError:
        # if empty or unexpected, raise
        raise
    return -val if negative else val


def main(output_path: str):
    # The relevant portion of the scenario containing the table
    table_text = """
    |crack spreads ( dollars per barrel )|1st qtr|2nd qtr|3rd qtr|4th qtr|2008|
    |-|-|-|-|-|-|
    |chicago lls 6-3-2-1|$ 0.07|$ 2.71|$ 7.81|$ 2.31|$ 3.27|
    |us gulf coast lls 6-3-2-1|$ 1.39|$ 1.99|$ 6.32|( $ 0.01 )|$ 2.45|
    """

    # Extract rows
    rows = [line.strip() for line in table_text.strip().split('\n') if line.strip().startswith('|')]
    # Skip header lines (first two rows)
    data_rows = rows[2:]

    values = {}
    for row in data_rows:
        # split by '|' and ignore first empty string because of leading '|'
        parts = row.split('|')[1:-1]  # drop first and last empty after split
        name = parts[0].strip().lower()
        year_value_str = parts[-1]
        values[name] = parse_value(year_value_str)

    chicago_2008 = values['chicago lls 6-3-2-1']
    gulf_2008 = values['us gulf coast lls 6-3-2-1']

    difference = chicago_2008 - gulf_2008

    # Format with dollar sign and two decimal places like "$ 0.82"
    answer = f"$ {difference:.2f}"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)