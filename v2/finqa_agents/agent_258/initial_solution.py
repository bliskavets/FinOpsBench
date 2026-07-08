import argparse
import re

# Embedded table as multiline string
TABLE = """
||preferred stock|common stock|paid-in capital|retained earnings|employee stock trust|accumulated other comprehensive income ( loss )|common stock held in treasury at cost|common stock issued to employee trust|non- redeemable non- controlling interests|total equity|
|-|-|-|-|-|-|-|-|-|-|-|
|balance at december 31 2011|$ 1508|$ 20|$ 22836|$ 40341|$ 3166|$ -157 ( 157 )|$ -2499 ( 2499 )|$ -3166 ( 3166 )|$ 8029|$ 70078|
|net income applicable to morgan stanley|2014|2014|2014|68|2014|2014|2014|2014|2014|68|
|net income applicable to nonredeemable noncontrolling interests|2014|2014|2014|2014|2014|2014|2014|2014|524|524|
|dividends|2014|2014|2014|-497 ( 497 )|2014|2014|2014|2014|2014|-497 ( 497 )|
|shares issued under employee plans and related tax effects|2014|2014|662|2014|-234 ( 234 )|2014|485|234|2014|1147|
|repurchases of common stock|2014|2014|2014|2014|2014|2014|-227 ( 227 )|2014|2014|-227 ( 227 )|
|net change in cash flow hedges|2014|2014|2014|2014|2014|6|2014|2014|2014|6|
|pension postretirement and other related adjustments|2014|2014|2014|2014|2014|-265 ( 265 )|2014|2014|5|-260 ( 260 )|
|foreign currency translation adjustments|2014|2014|2014|2014|2014|-128 ( 128 )|2014|2014|-125 ( 125 )|-253 ( 253 )|
|change in net unrealized gains on securities available for sale|2014|2014|2014|2014|2014|28|2014|2014|2014|28|
|purchase of additional stake in the wealth management joint venture|2014|2014|-107 ( 107 )|2014|2014|2014|2014|2014|-1718 ( 1718 )|-1825 ( 1825 )|
|reclassification to redeemable noncontrolling interests|2014|2014|2014|2014|2014|2014|2014|2014|-4288 ( 4288 )|-4288 ( 4288 )|
|other net increases|2014|2014|35|2014|2014|2014|2014|2014|892|927|
|balance at december 31 2012|$ 1508|$ 20|$ 23426|$ 39912|$ 2932|$ -516 ( 516 )|$ -2241 ( 2241 )|$ -2932 ( 2932 )|$ 3319|$ 65428|
"""

# Regular expression to grab the first integer (with optional sign) in a cell
NUM_RE = re.compile(r"[-+]?[0-9]+")


def extract_cash_returned(table: str) -> int:
    """Calculate total cash returned to shareholders in 2012: dividends + share repurchases."""
    # Split into lines that represent rows (start with '|') and have meaningful data
    lines = [line for line in table.strip().splitlines() if line.startswith('|') and not line.startswith('|-')]

    header = None
    data_rows = []
    for line in lines:
        # Split taking care to keep empty cells; strip leading and trailing '|'
        cells = [c.strip() for c in line.strip('|').split('|')]
        if header is None:
            header = cells  # first line after header separator is column names
            continue
        data_rows.append(cells)

    # Identify index of 'total equity' column (case insensitive)
    try:
        total_equity_idx = [h.lower() for h in header].index('total equity')
    except ValueError:
        raise RuntimeError('Total equity column not found')

    # Helper to extract numeric value from cell
    def cell_to_int(cell: str) -> int:
        match = NUM_RE.search(cell.replace('$', ''))
        if not match:
            raise ValueError(f"Cannot parse number from cell: {cell}")
        return int(match.group())

    # Variables to collect amounts (as positive cash outflows)
    dividends_amt = None
    repurchases_amt = None

    for row in data_rows:
        row_name = row[0].lower()
        cell = row[total_equity_idx]
        if 'dividends' in row_name:
            dividends_amt = abs(cell_to_int(cell))
        elif 'repurchases of common stock' in row_name:
            repurchases_amt = abs(cell_to_int(cell))

    if dividends_amt is None or repurchases_amt is None:
        raise RuntimeError('Failed to locate required rows')

    return dividends_amt + repurchases_amt


def main():
    parser = argparse.ArgumentParser(description='Compute answer and save to output file')
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    answer = extract_cash_returned(TABLE)

    # Write answer as string to output file
    with open(args.output, 'w') as f:
        f.write(str(answer))


if __name__ == '__main__':
    main()