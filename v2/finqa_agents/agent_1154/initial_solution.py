import argparse
import re

# The scenario table embedded as a multi-line string. In a real setting this
# would be part of the scenario description the agent receives.  For the
# synthetic environment we reproduce the exact table text and parse it rather
# than hard-coding the numerical answer.
TABLE_TEXT = """
||2015|2014|
|-|-|-|
|removal costs recovered through rates|$ 311|$ 301|
|pension and other postretirement benefitbalancing accounts|59|54|
|other|32|37|
|total regulatory liabilities|$ 402|$ 392|
"""


def parse_table(table_str):
    """Parse the markdown table and return a dict mapping row name -> dict(year -> value)."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # Discard header separator line ( |-|-|-| ) – keep header row for years.
    header_parts = [p.strip() for p in lines[0].split('|') if p.strip()]
    years = header_parts  # ['2015', '2014']
    data = {}
    # Start from line index 2 (skip header and separator)
    for row in lines[2:]:
        parts = [p.strip() for p in row.split('|') if p.strip()]
        if len(parts) < len(years) + 1:
            continue  # malformed row
        row_name = parts[0].lower()
        values = {}
        for idx, year in enumerate(years):
            val_str = parts[idx + 1]
            # Remove $ and commas and spaces
            val_clean = re.sub(r'[^0-9.-]', '', val_str)
            try:
                val = float(val_clean)
            except ValueError:
                val = None
            values[year] = val
        data[row_name] = values
    return data


def compute_percentage(removal, total):
    if total == 0:
        return None
    return round(removal / total * 100, 1)


def main(output_path):
    table_dict = parse_table(TABLE_TEXT)
    removal_2015 = table_dict['removal costs recovered through rates']['2015']
    total_reg_liab_2015 = table_dict['total regulatory liabilities']['2015']
    percent = compute_percentage(removal_2015, total_reg_liab_2015)
    answer = f"{percent}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
