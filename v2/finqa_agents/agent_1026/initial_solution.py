import argparse
import re

# The scenario includes the table that lists the minimum rental payments by fiscal year.
# We embed that table here exactly as it appears in the scenario so that we can parse it
# and compute the requested portion.
TABLE = """
|fiscal years|operating leases|
|-|-|
|2016|$ 21780|
|2017|16305|
|2018|8670|
|2019|4172|
|2020|3298|
|later years|5263|
|total|$ 59488|
"""

def _extract_amount(cell: str) -> int:
    """Convert a string like "$ 21780" or "16305" to an integer (21780, 16305)."""
    # Remove everything except digits
    digits = re.sub(r"[^0-9]", "", cell)
    return int(digits) if digits else 0

def compute_portion_after_five_years():
    # Parse the markdown table lines (skip header and separator)
    lines = [ln.strip() for ln in TABLE.strip().split("\n") if ln.strip()]
    data_lines = lines[3:]  # first three are header + separator + first data row index = 0? Wait see lines
    # Let's be safer: iterate all lines that start with '|'
    portion_after_5 = 0
    total = 0
    for ln in lines:
        if not ln.startswith('|'):
            continue
        parts = [p.strip() for p in ln.strip('|').split('|')]
        if len(parts) != 2:
            continue
        fiscal_year, value_cell = parts
        amount = _extract_amount(value_cell)
        if fiscal_year.lower() == 'later years':
            portion_after_5 = amount
        if fiscal_year.lower() == 'total':
            total = amount
    if total == 0:
        raise ValueError("Total amount not found or equal to 0, cannot compute portion.")
    portion = portion_after_5 / total * 100  # percentage
    # Round to one decimal place as in the expected answer "8.8%"
    portion_rounded = round(portion, 1)
    return f"{portion_rounded}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file to write the answer to')
    args = parser.parse_args()
    answer = compute_portion_after_five_years()
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()