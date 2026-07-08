import sys
import re
from argparse import ArgumentParser, Namespace

TABLE_TEXT = """
|( $ in millions )|total|2012|2013 - 2014|2015 - 2016|2017 and beyond|
|-|-|-|-|-|-|
|long-term debt|$ 1859|$ 29|$ 129|$ 396|$ 1305|
|interest payments on long-term debt ( 1 )|854|112|219|202|321|
|operating leases|124|21|32|23|48|
|purchase obligations ( 2 )|2425|1409|763|209|44|
|other long-term liabilities ( 3 )|587|66|96|67|358|
|total contractual obligations|$ 5849|$ 1637|$ 1239|$ 897|$ 2076|
"""

def extract_dollar_value(token: str) -> float:
    """Convert a token like '$ 1,859' or '1859' to float 1859.0"""
    token = token.strip()
    # Remove leading $ and spaces and commas
    token = token.lstrip('$').replace(',', '').strip()
    try:
        return float(token)
    except ValueError:
        # If still can't parse, return 0
        return 0.0

def get_value_for_row(row_name: str, table_text: str) -> float:
    """Find the numeric value in the 'total' column for a given row name."""
    for line in table_text.splitlines():
        if not line.startswith('|'):
            continue
        # Remove leading/trailing pipe and split
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if not cells:
            continue
        if cells[0].lower() == row_name.lower():
            # The next cell should be the total amount
            if len(cells) < 2:
                raise ValueError(f"Row '{row_name}' malformed: {cells}")
            return extract_dollar_value(cells[1])
    raise ValueError(f"Row '{row_name}' not found in table.")

def compute_ratio() -> float:
    long_term_debt = get_value_for_row('long-term debt', TABLE_TEXT)
    total_obligations = get_value_for_row('total contractual obligations', TABLE_TEXT)
    if total_obligations == 0:
        raise ZeroDivisionError("Total obligations is zero, cannot compute ratio.")
    return long_term_debt / total_obligations

def main(args: Namespace):
    ratio = compute_ratio()
    # As per the expected answer, round to two decimal places
    ratio_rounded = round(ratio, 2)
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(f"{ratio_rounded:.2f}")

if __name__ == "__main__":
    parser = ArgumentParser(description="Compute ratio of long-term debt to total contractual obligations.")
    parser.add_argument('--output', required=True, help='Path to the file where the answer will be written.')
    args = parser.parse_args()
    main(args)
