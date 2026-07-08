import argparse

TABLE_TEXT = """
|2017|$ 176138|
|-|-|
|2018|166961|
|2019|142987|
|2020|124856|
|2021|118168|
|2022 and thereafter|626495|
|total future minimum sponsorship and other payments|$ 1355605|
"""

def parse_table(table_text: str):
    """Parses the simple pipe-separated table and returns a list of (key, value) tuples.
    Monetary values are converted to integers.
    """
    rows = []
    for line in table_text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith('|-'):
            continue  # skip the markdown separator row or empty lines
        if not line.startswith('|'):
            continue  # malformed line, skip
        parts = line.split('|')[1:-1]  # first and last parts are empty because of leading/ending |
        if len(parts) != 2:
            continue  # skip unexpected format
        key = parts[0].strip()
        value_str = parts[1].strip().replace('$', '').replace(',', '').replace(' ', '')
        # Some rows may have non-numeric characters (e.g., $), clean them.
        try:
            value = int(value_str)
        except ValueError:
            # if value_str cannot be converted, skip row
            continue
        rows.append((key, value))
    return rows

def compute_portion_due_next_12_months(parsed_rows):
    """Computes the portion (percentage) of total payments due in the next 12 months (year 2017)."""
    total = None
    next_12_months = None
    for key, value in parsed_rows:
        # Identify the row for the upcoming year (2017) and the total row.
        normalized_key = key.lower()
        if normalized_key.startswith('2017'):
            next_12_months = value
        elif 'total future minimum sponsorship' in normalized_key:
            total = value
    if total is None or next_12_months is None:
        raise ValueError("Required rows not found in the table.")
    portion = (next_12_months / total) * 100
    # Round to one decimal point as in the expected answer (13.0%)
    return round(portion, 1)

def main():
    parser = argparse.ArgumentParser(description="Compute portion of total sponsorship payments due in next 12 months.")
    parser.add_argument('--output', type=str, required=True, help='Path to output file where the answer will be written.')
    args = parser.parse_args()

    parsed_rows = parse_table(TABLE_TEXT)
    portion_percent = compute_portion_due_next_12_months(parsed_rows)
    answer = f"{portion_percent}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()