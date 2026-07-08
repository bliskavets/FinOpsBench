import argparse
import re

table_str = """
|( in millions )|2012|2011|2010|
|-|-|-|-|
|balance at january 1|$ 70.3|$ 68.1|$ 2014|
|contribution by dow jones|2014|2014|675.0|
|distribution to dow jones|2014|2014|-607.5 ( 607.5 )|
|allocation of stock-based compensation|2014|0.1|2014|
|total comprehensive income attributable to redeemable non-controlling interest|10.5|2.1|0.6|
|balance at december 31|$ 80.8|$ 70.3|$ 68.1|
"""

def extract_amount(cell: str) -> float:
    """Extract numeric value from a table cell like '$ 70.3' or '70.3'."""
    # remove dollar sign, commas and surrounding spaces
    cell = cell.replace("$", "").replace(",", "").strip()
    # some cells might have parenthesis or additional annotations
    # focus on first number that appears which may include negative sign and decimals
    match = re.search(r"-?\d+\.\d+|-?\d+", cell)
    if not match:
        raise ValueError(f"Cannot find number in cell: {cell}")
    return float(match.group(0))

def get_balance_values(table: str):
    """Return tuple (balance_2010, balance_2011) as floats."""
    lines = [line.strip() for line in table.splitlines() if line.strip()]
    # find the row that starts with |balance at december 31|
    balance_line = None
    for line in lines:
        if line.lower().startswith('|balance at december 31'):
            balance_line = line
            break
    if balance_line is None:
        raise ValueError("Balance row not found")
    # split by '|' ignoring first empty cell
    parts = [p.strip() for p in balance_line.split('|') if p.strip()]
    # parts[0] should be the row label, then 2012, 2011, 2010 values follow
    if len(parts) < 4:
        raise ValueError("Unexpected table format for balance row")
    value_2012, value_2011, value_2010 = parts[1:4]
    balance_2010 = extract_amount(value_2010)
    balance_2011 = extract_amount(value_2011)
    return balance_2010, balance_2011

def compute_percentage_change(old: float, new: float) -> float:
    return (new - old) / old * 100.0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file to write the answer')
    args = parser.parse_args()

    balance_2010, balance_2011 = get_balance_values(table_str)
    pct_change = compute_percentage_change(balance_2010, balance_2011)
    # Round to one decimal as in the expected answer "3.2%"
    answer = f"{pct_change:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()