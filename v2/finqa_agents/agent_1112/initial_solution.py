import argparse
import re

TABLE = """
|$ in millions|year ended december 2018|year ended december 2017|year ended december 2016|
|-|-|-|-|
|equity securities|$ 4455|$ 4578|$ 2573|
|debt securities and loans|3795|2660|1689|
|total net revenues|8250|7238|4262|
|provision for credit losses|674|657|182|
|operating expenses|3365|2796|2386|
|pre-taxearnings|$ 4211|$ 3785|$ 1694|
"""

def extract_numbers(cell: str):
    """Extract numeric value from a table cell like '$ 4,211'"""
    # Remove anything that is not digit or dot
    cleaned = re.sub(r"[^0-9\.]+", "", cell)
    # Empty cell -> None
    return int(cleaned) if cleaned else None

def get_equity_securities_values(table: str):
    lines = [line.strip() for line in table.strip().splitlines() if line.strip().startswith("|")]
    for line in lines:
        # Split keeping empty due to leading |, discard last empty after trailing |
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if not parts:
            continue
        if parts[0].lower().startswith('equity securities'):
            # parts[1], parts[2], parts[3] correspond to 2018, 2017, 2016
            nums = [extract_numbers(p) for p in parts[1:4]]
            return nums
    raise ValueError('Equity securities row not found')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    values = get_equity_securities_values(TABLE)  # [2018, 2017, 2016]
    largest = max(values)
    with open(args.output, 'w') as f:
        f.write(str(largest))

if __name__ == '__main__':
    main()
