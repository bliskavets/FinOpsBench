import argparse
import re

def parse_markdown_table(table_str):
    rows = []
    # split into lines
    for line in table_str.strip().splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # skip separator or malformed
        parts = [cell.strip() for cell in line.strip('|').split('|')]
        if len(parts) < 2:
            continue
        rows.append(parts[:2])
    return rows


def clean_amount(amount_str):
    """Convert amount string like "$ 500" or "-2 ( 2 )" to float."""
    # remove dollar signs, commas, percent symbols, parentheses not for negatives, etc.
    amt = amount_str.replace('$', '').replace(',', '').strip()
    # Handle cases like "-2 ( 2 )" -> "-2"
    match = re.match(r'([\-\d\.]+)', amt)
    if match:
        amt = match.group(1)
    try:
        return float(amt)
    except ValueError:
        return 0.0


def compute_percentage(table_str):
    rows = parse_markdown_table(table_str)
    floating_total = 0.0
    net_proceeds = None
    for description, amount_str in rows:
        amount = clean_amount(amount_str)
        desc_lower = description.lower()
        if 'net proceeds' in desc_lower:
            net_proceeds = amount
        # capture both floating rate lines (2015 and 2016) as per question
        if 'floating rate' in desc_lower and ('2015' in desc_lower or '2016' in desc_lower):
            floating_total += amount
    if net_proceeds is None or net_proceeds == 0:
        raise ValueError('Net proceeds not found or zero.')
    percentage = round(floating_total / net_proceeds * 100, 2)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The markdown table extracted from the scenario
    table_markdown = """
|floating rate due december 15 2015|$ 500|
|-|-|
|floating rate due december 15 2016|350|
|1.20% ( 1.20 % ) due december 15 2016 ( 1 )|650|
|2.25% ( 2.25 % ) due december 15 2018|750|
|discount and issuance costs|-2 ( 2 )|
|net proceeds|$ 2248|
"""

    answer = compute_percentage(table_markdown)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()