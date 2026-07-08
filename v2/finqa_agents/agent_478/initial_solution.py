import argparse
import re


def parse_table(table_str: str):
    """Parse markdown-like table returning a mapping label -> numeric value.

    The function is defensive – it ignores rows whose *value* field cannot be
    converted to a number (e.g., header rows such as "dec . 31 2007").
    """
    rows = {}
    for line in table_str.splitlines():
        line = line.strip()
        # Skip separators or empty lines
        if not line or line.startswith('|-'):
            continue
        # We only process markdown rows that both start and end with '|'
        if line.startswith('|') and line.endswith('|'):
            # Split the line on the pipe symbol – drop the leading/trailing pipe
            parts = [p.strip() for p in line.strip('|').split('|')]
            if len(parts) != 2:
                continue  # malformed row – skip
            label, value_str = parts

            # Remove currency symbols and commas for clean number detection
            cleaned_value = value_str.replace('$', '').replace(',', '').strip()

            # Look for *at least one digit* in the cleaned value
            num_match = re.search(r"(\d+[\.\d]*)", cleaned_value)
            if not num_match:
                # Header row such as "dec . 31 2007" – skip
                continue
            try:
                value = float(num_match.group(1))
            except ValueError:
                # Defensive – skip if still not a valid float
                continue

            rows[label.lower()] = value
    return rows


def compute_percentage(rows):
    one_year_or_less = rows.get('due in one year or less')
    total = rows.get('total marketable securities')
    if one_year_or_less is None or total is None or total == 0:
        raise ValueError("Required data missing from table.")
    percent = (one_year_or_less / total) * 100
    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the requested percentage from the provided table.")
    parser.add_argument('--output', required=True, help='Path to the file where the answer will be written')
    args = parser.parse_args()

    # Embedded table extracted from the scenario description (kept verbatim)
    table_str = """
|( millions )|dec . 31 2007|
|-|-|
|due in one year or less|$ 231|
|due after one year through three years|545|
|due after three years through five years|221|
|due after five years|62|
|total marketable securities|$ 1059|
"""

    rows = parse_table(table_str)
    answer = compute_percentage(rows)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()