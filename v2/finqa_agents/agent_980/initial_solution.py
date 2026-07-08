import argparse
import re
import json

SCENARIO_TEXT = """
||2017|2016|2015|
|-|-|-|-|
|interest net of capitalized interest|$ 275305|$ 252030|$ 222088|
|income taxes net of refunds received|$ 188946|$ -39293 ( 39293 )|$ 41108|
"""


def extract_numbers_from_row(table_text: str, row_name: str):
    """Extract the numeric values for 2017 and 2016 for the given row name."""
    # find the line that starts with |<row_name>| ignoring case and leading/trailing spaces
    pattern = re.compile(rf"\|\s*{re.escape(row_name)}\s*\|([^\n]+)")
    match = pattern.search(table_text)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in table.")

    # split the captured group by '|' to get the yearly values
    row_values_segment = match.group(1)
    # ensure ending '|' trimmed
    row_values_segment = row_values_segment.rstrip('|')
    parts = [p.strip() for p in row_values_segment.split('|')]
    # we expect values for 2017, 2016, 2015 in that order
    if len(parts) < 2:
        raise ValueError("Unexpected table format – not enough yearly values found.")
    # clean the dollar signs, commas, parentheses, and spaces
    def clean(val: str) -> int:
        # remove dollar sign and spaces
        val = val.replace('$', '').replace(',', '').strip()
        # handle parentheses for negative numbers
        if '(' in val and ')' in val:
            val = '-' + val.replace('(', '').replace(')', '').strip()
        return int(float(val))

    value_2017 = clean(parts[0])
    value_2016 = clean(parts[1])
    return value_2017, value_2016


def calculate_percentage_increase(old: int, new: int) -> float:
    """Return percentage increase from old to new."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    return ((new - old) / old) * 100


def main(output_path: str):
    row_name = "interest net of capitalized interest"
    value_2017, value_2016 = extract_numbers_from_row(SCENARIO_TEXT, row_name)
    percent_increase = calculate_percentage_increase(value_2016, value_2017)
    # Round to 3 decimal places to match expected precision
    answer = f"{percent_increase:.3f}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)
