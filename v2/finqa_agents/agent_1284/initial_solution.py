import argparse
import re
import sys

SCENARIO = """
|performance share units|grants|
|-|-|
|outstanding at january 1 2011 ( non-vested )|556186|
|granted ( 1 )|354660|
|vesting and transfer of ownership to recipients|-136058 ( 136058 )|
|outstanding at december 31 2011 ( non-vested )|774788|
"""

def extract_number(pattern: str, text: str) -> int:
    """Helper to extract first integer (with optional sign) after a given pattern"""
    line_regex = re.compile(pattern, re.IGNORECASE)
    for line in text.splitlines():
        if line_regex.search(line):
            # grab first signed or unsigned integer in the line
            num_match = re.search(r"[-]?\d[\d,]*", line.replace(",", ""))
            if num_match:
                return int(num_match.group())
    raise ValueError(f"Number for pattern '{pattern}' not found")


def compute_balance_without_grants(table_text: str) -> int:
    start_of_year = extract_number(r"outstanding at january 1", table_text)
    granted = extract_number(r"^\|granted", table_text)
    # Vesting row may have negative then parentheses; ensure we capture signed
    vested_line_pattern = r"vesting and transfer"
    vested_raw = extract_number(vested_line_pattern, table_text)
    # If the captured number is positive but there is a '-' sign in the line but not attached, detect
    for line in table_text.splitlines():
        if re.search(vested_line_pattern, line, re.IGNORECASE):
            if '-' in line.split('|')[-2]:  # value cell may include '-'
                vested_raw = -abs(vested_raw)
            break
    vested = vested_raw

    # Balance without considering grants:
    balance_without_grants = start_of_year + vested  # vested is negative
    return balance_without_grants


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    answer = compute_balance_without_grants(SCENARIO)

    with open(args.output, 'w') as f:
        f.write(str(answer))

if __name__ == '__main__':
    main()