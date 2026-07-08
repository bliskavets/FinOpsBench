import argparse
import re

def parse_table(table_str):
    """Parse a simple two-column pipe separated table and return a dict mapping left column to numeric value."""
    data = {}
    # split lines, skip header separator lines
    for line in table_str.strip().splitlines():
        line = line.strip()
        if not line or line.startswith('|-'):
            continue  # skip separator rows like |-| or empty lines
        # Expect rows like |label|value|
        parts = [p.strip() for p in line.split('|') if p.strip()]
        if len(parts) != 2:
            continue  # header or malformed
        label, value_str = parts
        # remove characters like $ , ( ) and spaces
        value_clean = re.sub(r'[^0-9.-]', '', value_str)
        try:
            value = float(value_clean)
        except ValueError:
            continue
        data[label.lower()] = value
    return data

def compute_percentage(data, part_key, total_key):
    part = data[part_key]
    total = data[total_key]
    if total == 0:
        raise ValueError("Total cannot be zero")
    return round(part / total * 100, 1)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of total assets allocated to undeveloped land.")
    parser.add_argument('--output', required=True, help='Output file to write the answer to')
    args = parser.parse_args()

    # Table copied from scenario (two-column markdown style)
    table_str = """
    |operating rental properties|$ 602011|
    |-|-|
    |undeveloped land|154300|
    |total real estate investments|756311|
    |other assets|10478|
    |lease related intangible assets|86047|
    |goodwill|14722|
    |total assets acquired|867558|
    |debt assumed|-148527 ( 148527 )|
    |other liabilities assumed|-5829 ( 5829 )|
    |purchase price net of assumed liabilities|$ 713202|
    """

    data = parse_table(table_str)

    percentage = compute_percentage(data, 'undeveloped land', 'total assets acquired')

    answer = f"{percentage}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()