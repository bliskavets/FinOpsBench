import argparse
import re

# The multi-line string containing the snippet with the table exactly as it appears in the task statement
SCENARIO_TABLE = """
||amount ( in thousands )|
|-|-|
|2018|$ 17188|
|2019|17188|
|2020|17188|
|2021|17188|
|2022|17188|
|years thereafter|240625|
|total|326565|
|less : amount representing interest|292209|
|present value of net minimum lease payments|$ 34356|
"""


def _clean_number(value: str) -> int:
    """Convert a string like '$ 17,188' or '17188' into an int (in thousands)."""
    # Remove dollar signs, commas, pipes, extra spaces, etc.
    cleaned = re.sub(r"[^0-9]", "", value)
    return int(cleaned)


def extract_values_from_table(table_text: str):
    """Parse the markdown‐styled table and return a dict of row_label -> numeric value."""
    values = {}
    for line in table_text.strip().splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith('||') or line.startswith('|-|'):
            # Skip the header separator rows (||, |-|) etc.
            continue
        # Drop the leading and trailing pipe and split on pipe
        parts = [part.strip() for part in line.strip('|').split('|')]
        if len(parts) != 2:
            continue  # Ignore malformed lines
        label, number_str = parts
        values[label.lower()] = _clean_number(number_str)
    return values


def compute_percentage(values: dict) -> str:
    lease_2022 = values['2022']  # amount in thousands
    pv_net = values['present value of net minimum lease payments']  # amount in thousands
    percentage = lease_2022 / pv_net * 100
    # Round to one decimal place, keeping trailing zero to match formatting
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write answer')
    args = parser.parse_args()

    values = extract_values_from_table(SCENARIO_TABLE)
    answer = compute_percentage(values)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
