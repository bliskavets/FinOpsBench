import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

def parse_value(cell: str) -> float:
    """Extract numeric value from a table cell string like '-2047 ( 2047 )' or '$ 2880'"""
    # Remove dollar signs, commas
    cleaned = cell.replace('$', '').replace(',', '')
    # Find all numbers (including negatives) in the string
    numbers = re.findall(r'-?\d+(?:\.\d+)?', cleaned)
    if not numbers:
        raise ValueError(f"No numeric value found in cell: {cell}")
    # We assume the first number is the signed value
    value = float(numbers[0])
    return value


def main():
    table_md = """|cash flowsmillions of dollars|2006|2005|2004|
|-|-|-|-|
|cash provided by operating activities|$ 2880|$ 2595|$ 2257|
|cash used in investing activities|-2042 ( 2042 )|-2047 ( 2047 )|-1732 ( 1732 )|
|cash used in financing activities|-784 ( 784 )|-752 ( 752 )|-75 ( 75 )|
|net change in cash and cash equivalents|$ 54|$ -204 ( 204 )|$ 450|"""

    # Parse the markdown table into rows
    rows = [row.strip() for row in table_md.strip().split('\n') if row.strip() and not row.startswith('|-')]

    header = rows[0].split('|')[2:5]  # years: 2006,2005,2004
    data_rows = rows[1:]

    data_dict = {}
    for row in data_rows:
        parts = row.split('|')
        label = parts[1].strip()
        year_values = parts[2:5]
        data_dict[label] = {header[i].strip(): year_values[i].strip() for i in range(len(header))}

    invest_2005_cell = data_dict['cash used in investing activities']['2005']
    finance_2005_cell = data_dict['cash used in financing activities']['2005']

    invest_2005 = abs(parse_value(invest_2005_cell))
    finance_2005 = abs(parse_value(finance_2005_cell))

    ratio = invest_2005 / finance_2005

    # Round to two decimal places similar to provided answer 2.72
    ratio_rounded = Decimal(ratio).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    print(ratio_rounded)

    return str(ratio_rounded)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=False, default=None, help='File to write the answer to')
    args = parser.parse_args()
    answer = main()
    if args.output:
        with open(args.output, 'w') as f:
            f.write(answer)
