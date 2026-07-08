import argparse
import re

# Scenario table embedded as string (extracted from scenario description)
TABLE_STR = """
|( in thousands )|amount|weighted average useful life ( years )|
|-|-|-|
|customer contracts and relationships|$ 576900|11|
|purchased technology|444500|7|
|backlog|105800|2|
|non-competition agreements|12100|2|
|trademarks|328500|9|
|total identifiable intangible assets|1467800||
|net liabilities assumed|-191288 ( 191288 )|n/a|
|goodwill ( 1 )|3459751|n/a|
|total estimated purchase price|$ 4736263||
"""

def extract_row(table_str, keyword):
    """Return the row (as list of columns) whose first column matches keyword (case-insensitive)."""
    for line in table_str.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue
        parts = [p.strip() for p in line.strip('|').split('|')]
        if not parts:
            continue
        if parts[0].lower() == keyword.lower():
            return parts
    return None

def clean_number(num_str):
    """Convert a string like '$ 328500' or '328,500' to int."""
    # remove everything except digits and minus sign
    digits = re.sub(r'[^0-9\-]', '', num_str)
    if digits == '':
        return None
    return int(digits)

def main():
    row = extract_row(TABLE_STR, 'trademarks')
    if row is None:
        raise ValueError("Trademarks row not found in table.")
    amount_str = row[1]
    life_str = row[2]
    amount = clean_number(amount_str)
    useful_life = clean_number(life_str)
    if amount is None or useful_life is None or useful_life == 0:
        raise ValueError("Invalid data for computation.")
    yearly_amortization = amount // useful_life  # integer division because numbers are in thousands
    answer = str(yearly_amortization)
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output answer file')
    args = parser.parse_args()

    result = main()
    with open(args.output, 'w') as f:
        f.write(result)
