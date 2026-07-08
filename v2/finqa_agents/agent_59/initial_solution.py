import argparse
import re

SCENARIO_TABLE = """
|2017|$ 176138|
|-|-|
|2018|166961|
|2019|142987|
|2020|124856|
|2021|118168|
|2022 and thereafter|626495|
|total future minimum sponsorship and other payments|$ 1355605|
"""


def parse_table(table_str):
    """Parses the markdown-like table and returns a dict mapping the first column to the
    numeric value found in the second column."""
    rows = [r for r in table_str.strip().splitlines() if r.strip() and not r.startswith('|-')]
    data = {}
    for row in rows:
        parts = row.strip('|').split('|')
        if len(parts) < 2:
            continue
        key = parts[0].strip().lower()
        value_raw = parts[1]
        # Remove everything except digits
        value_digits = re.sub(r'[^0-9]', '', value_raw)
        if not value_digits:
            continue
        data[key] = int(value_digits)
    return data


def compute_percentage(data_dict, target_key, total_key):
    n = data_dict[target_key]
    d = data_dict[total_key]
    percentage = n / d * 100
    # As in the disclosure, whole-number percentage seems appropriate
    return f"{round(percentage)}%"


def main(output_file):
    table_data = parse_table(SCENARIO_TABLE)
    answer = compute_percentage(table_data, '2018', 'total future minimum sponsorship and other payments')
    with open(output_file, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer for sponsorship question.")
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()
    main(args.output)