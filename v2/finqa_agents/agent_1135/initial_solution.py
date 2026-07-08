import argparse
import re

TABLE = """
|tower cash flow for the three months ended december 31 2006|$ 157311|
|-|-|
|consolidated cash flow for the twelve months ended december 31 2006|$ 591 050|
|less : tower cash flow for the twelve months ended december 31 2006|-612366 ( 612366 )|
|plus : four times tower cash flow for the three months ended december 31 2006|629244|
|adjusted consolidated cash flow for the twelve months ended december 31 2006|$ 607928|
|non-tower cash flow for the twelve months ended december 31 2006|$ -22614 ( 22614 )|
"""

def _clean_number(s: str) -> int:
    """Remove $, commas, spaces and parentheses annotations, return signed integer."""
    # Detect explicit negative sign first
    s = s.strip()
    sign = -1 if s.startswith('-') else 1
    # Remove everything except digits
    digits = re.sub(r'[^0-9]', '', s)
    if not digits:
        return 0
    return sign * int(digits)


def extract_cash_flows(table: str):
    adjusted_cf = None
    non_tower_cf = None
    for line in table.splitlines():
        lower = line.lower()
        if 'adjusted consolidated cash flow' in lower and adjusted_cf is None:
            # value after last pipe
            parts = line.split('|')
            if len(parts) >= 3:
                raw_val = parts[2]
                adjusted_cf = _clean_number(raw_val)
        elif 'non-tower cash flow' in lower and non_tower_cf is None:
            parts = line.split('|')
            if len(parts) >= 3:
                raw_val = parts[2]
                non_tower_cf = _clean_number(raw_val)
    if adjusted_cf is None or non_tower_cf is None:
        raise ValueError('Required values not found in table')
    return adjusted_cf, non_tower_cf


def calculate_percentage(non_tower_cf: int, adjusted_cf: int) -> str:
    if adjusted_cf == 0:
        raise ZeroDivisionError('Adjusted consolidated cash flow is zero')
    percentage = non_tower_cf / adjusted_cf * 100
    # Round to one decimal place as in expected answer
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    adjusted_cf, non_tower_cf = extract_cash_flows(TABLE)
    result = calculate_percentage(non_tower_cf, adjusted_cf)

    with open(args.output, 'w') as f:
        f.write(result)


if __name__ == '__main__':
    main()
