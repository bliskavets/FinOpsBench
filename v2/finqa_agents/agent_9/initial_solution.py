import argparse
import re

def parse_table(table_str):
    """Parse the markdown table string and return list of dicts"""
    lines = [line.strip() for line in table_str.strip().split('\n') if line.strip()]
    # Skip header separator line starting with |- (second line)
    headers = [h.strip().lower() for h in lines[0].split('|') if h]
    rows = []
    for line in lines[2:]:  # skip header and separator
        parts = [p.strip() for p in line.split('|') if p]
        if len(parts) != len(headers):
            continue  # ignore malformed
        row = dict(zip(headers, parts))
        rows.append(row)
    return rows

SCENARIO_TABLE = """
|period|total numberof sharespurchased ( 1 )|averageprice paidper share ( 2 )|total number ofshares purchasedas part ofpublicly announcedplan or program|maximum dollarvalue of sharesauthorized for repurchase underpublicly announcedplan or program ( 1 ) ( in millions )|
|-|-|-|-|-|
|september 30 2018 2013 november 3 2018|543900|$ 42.64|495543|$ 254|
|november 4 2018 2013 december 1 2018|650048|$ 44.49|623692|$ 226|
|december 2 2018 2013 december 29 2018|1327657|$ 42.61|1203690|$ 175|
|total|2521605|$ 43.10|2322925||
"""


def clean_number(value_str):
    """Convert value like '$ 42.61' to float or int depending"""
    # remove $ and commas and spaces
    clean = value_str.replace('$', '').replace(',', '').strip()
    # if it contains a decimal point -> float else int
    return float(clean) if '.' in clean else int(clean)


def compute_cash_outflow_for_december(table_rows):
    # identify row whose period starts with 'december'
    dec_row = None
    for row in table_rows:
        if row['period'].lower().startswith('december'):
            dec_row = row
            break
    if dec_row is None:
        raise ValueError('December period row not found')
    shares_purchased = clean_number(dec_row['total numberof sharespurchased ( 1 )'])
    avg_price = clean_number(dec_row['averageprice paidper share ( 2 )'])
    cash_outflow = shares_purchased * avg_price  # in dollars
    cash_outflow_million = cash_outflow / 1_000_000  # convert to millions
    # round to one decimal as per expected answer formatting
    return round(cash_outflow_million, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_rows = parse_table(SCENARIO_TABLE)
    result = compute_cash_outflow_for_december(table_rows)

    with open(args.output, 'w') as f_out:
        f_out.write(str(result))

if __name__ == '__main__':
    main()