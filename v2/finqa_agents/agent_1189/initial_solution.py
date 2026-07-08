import argparse
import re

# The table embedded as a raw multiline string exactly as in the scenario
TABLE_STR = r"""
|years ended december 31|pension benefits 2013|pension benefits 2012|pension benefits 2011|pension benefits 2013|pension benefits 2012|2011|
|-|-|-|-|-|-|-|
|service cost|$ 682|$ 555|$ 619|$ 102|$ 82|$ 110|
|interest cost|665|661|718|107|121|141|
|expected return on plan assets|-1097 ( 1097 )|-970 ( 970 )|-972 ( 972 )|-126 ( 126 )|-136 ( 136 )|-142 ( 142 )|
|net amortization|336|185|201|-50 ( 50 )|-35 ( 35 )|-17 ( 17 )|
|termination benefits|58|27|59|50|18|29|
|curtailments|-23 ( 23 )|-10 ( 10 )|-86 ( 86 )|-11 ( 11 )|-7 ( 7 )|1|
|settlements|23|18|4|2014|2014|2014|
|net periodic benefit cost|$ 644|$ 466|$ 543|$ 72|$ 43|$ 122|
"""

def extract_first_int(cell: str) -> int:
    """Extracts the first signed integer found in the cell string."""
    match = re.search(r"[-+]?[0-9]+", cell.replace(',', ''))
    if not match:
        raise ValueError(f"No integer found in cell: {cell}")
    return int(match.group())


def compute_variation_expected_return(table_str: str) -> int:
    """Computes the absolute variation between 2013 and 2012 expected return on plan assets."""
    target_row = None
    for line in table_str.splitlines():
        if 'expected return on plan assets' in line.lower():
            target_row = line
            break
    if target_row is None:
        raise ValueError("Row for expected return on plan assets not found.")

    # Split the row on '|' and strip whitespace, removing possible empty leading/trailing items
    cells = [c.strip() for c in target_row.split('|') if c.strip()]

    # cells[0] should be the descriptor, cells[1] is 2013 value, cells[2] is 2012 value
    if len(cells) < 3:
        raise ValueError("Table row does not have enough columns for 2013 and 2012 values.")

    value_2013 = extract_first_int(cells[1])
    value_2012 = extract_first_int(cells[2])

    variation = abs(value_2013 - value_2012)
    return variation


def main():
    parser = argparse.ArgumentParser(description="Compute variation in expected return on plan assets between 2013 and 2012.")
    parser.add_argument('--output', required=True, help='Path to output file to write the answer')
    args = parser.parse_args()

    variation = compute_variation_expected_return(TABLE_STR)

    with open(args.output, 'w') as f:
        f.write(str(variation))


if __name__ == '__main__':
    main()