import argparse
import re

# The scenario table provided in the prompt (kept verbatim so that the code reasons from it and not hard-codes the answer)
TABLE_RAW = """
|2019|$ 124176|
|-|-|
|2020|159979|
|2021|195848|
|2022|267587|
|2023|3945053|
|2024 and thereafter|475000|
|total|$ 5167643|
"""

def parse_table(table_raw: str):
    """Parses the markdown looking table into a dict of {year_label: amount_int}."""
    rows = [line.strip() for line in table_raw.strip().splitlines() if line.strip()]
    # remove separator line containing |-|-| if present
    cleaned_rows = [r for r in rows if not set(r) <= {'|', '-', ' '}]

    data = {}
    for row in cleaned_rows:
        # row expected looks like: |2019|$ 124176|
        cells = [c.strip() for c in row.split('|') if c.strip()]
        if len(cells) != 2:
            continue  # skip malformed rows
        year_label, amount_raw = cells
        # remove any non-digit characters from amount
        amount_int = int(re.sub(r'[^0-9]', '', amount_raw))
        data[year_label.lower()] = amount_int
    return data


def compute_increase(data):
    """Return the increase from 2019 to '2024 and thereafter' in thousands."""
    base = data.get('2019')
    future = data.get('2024 and thereafter')
    if base is None or future is None:
        raise ValueError("Required keys not found in data table.")
    return future - base


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output answer file')
    args = parser.parse_args()

    data = parse_table(TABLE_RAW)
    increase = compute_increase(data)

    # The question expects the answer in the format "350824 thousand"
    answer_str = f"{increase} thousand"

    with open(args.output, 'w') as f:
        f.write(answer_str)


if __name__ == '__main__':
    main()
