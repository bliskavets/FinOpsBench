import argparse
import re

# The scenario description and table provided (for internal computation purposes)
SCENARIO_TEXT = """
||total ( in$ millions )|
|-|-|
|2006|155|
|2007|29|
|2008|22|
|2009|40|
|2010|28|
|thereafter ( 1 )|3163|
|total|3437|
"""


def extract_debt_data(table_markdown: str):
    """Parse the markdown table and return a dict {label: value}."""
    debt_dict = {}
    # each row starts and ends with '|'
    for line in table_markdown.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # skip non-table lines
        # ignore header separators (e.g. |-| -| ) by checking if line contains '-' only after removing pipes
        inner = line.strip('|')
        if set(inner.replace('-', '').strip()) == set():
            # line with only dashes -> skip
            continue
        parts = [p.strip() for p in inner.split('|') if p.strip()]
        if len(parts) != 2:
            continue  # malformed
        label, value = parts
        # remove any annotation inside parentheses for label when mapping specific year strings
        normalized_label = label.lower().strip()
        try:
            # Clean numeric value (remove commas and annotations)
            numeric_value = float(re.sub(r'[^0-9.+-]', '', value))
            debt_dict[normalized_label] = numeric_value
        except ValueError:
            # skip non-numeric values
            continue
    return debt_dict


def compute_portion_due_within_12_months(debt_dict):
    # The year immediately following the balance sheet date (2006) represents debt due within 12 months.
    # Keys were normalized to lowercase strings; use '2006' and 'total'.
    due_2006 = debt_dict.get('2006')
    total_debt = debt_dict.get('total')
    if due_2006 is None or total_debt is None:
        raise ValueError("Required data not found in the table.")
    portion = due_2006 / total_debt * 100.0
    # Round to one decimal place to match reported 4.5%
    return round(portion, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output answer file')
    args = parser.parse_args()

    debt_data = extract_debt_data(SCENARIO_TEXT)
    portion_percent = compute_portion_due_within_12_months(debt_data)
    answer = f"{portion_percent}%"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()