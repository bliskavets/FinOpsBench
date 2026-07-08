import argparse, re, json, sys, os
from decimal import Decimal, ROUND_HALF_UP

table_str = """
||2014|2013|
|-|-|-|
|u.s . life insurance subsidiaries includes domestic captive insurance subsidiaries in 2013|$ 7157|$ 6639|
|property and casualty insurance subsidiaries|8069|8022|
|total|$ 15226|$ 14661|
"""

def extract_2014_value(row_keyword):
    """Extract the 2014 numeric value from the markdown table for a given row keyword"""
    for line in table_str.splitlines():
        if '|' not in line:
            continue
        cells = [c.strip() for c in line.strip().split('|') if c.strip()!='']
        # Now cells[0] is the row label when present
        if not cells:
            continue
        label = cells[0].lower()
        if row_keyword in label:
            # 2014 value should be cells[1]
            if len(cells) < 2:
                raise ValueError("Malformed table line: " + line)
            value_raw = cells[1]
            # remove $ , commas and spaces
            value_clean = re.sub(r'[^0-9.]', '', value_raw)
            return Decimal(value_clean)
    raise ValueError(f"Row with keyword '{row_keyword}' not found")

def main(output_path):
    prop_casualty = extract_2014_value('property and casualty')
    total = extract_2014_value('total')
    if total == 0:
        raise ZeroDivisionError("Total statutory surplus for 2014 is zero, cannot compute proportion")
    percentage = (prop_casualty / total * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    answer = f"{percentage}%"
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer for statutory surplus question")
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()
    main(args.output)
