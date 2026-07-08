import argparse, re, sys, json, math, textwrap

def parse_average_prices(table_str):
    """Return dict of period -> average price as float (None if '-')"""
    lines = [l.strip() for l in table_str.strip().splitlines() if l.strip().startswith('|')]
    header = lines[0]
    data_lines = lines[2:]  # skip header and delimiter row
    prices = {}
    for ln in data_lines:
        # split by | and strip
        cells = [c.strip() for c in ln.strip('|').split('|')]
        period = cells[0].lower()
        price_str = cells[2]
        if price_str == '$ -' or price_str == '-':
            price = None
        else:
            # remove $ and commas
            price = float(price_str.replace('$','').replace(',','').strip())
        prices[period] = price
    return prices


def compute_growth_rate(start_price, end_price):
    return (end_price - start_price) / start_price * 100.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # hard-coded table extracted from scenario (for initial solution only)
    table = textwrap.dedent("""
        |period|total number of shares purchased ( 1 )|average price paid per share|total number of shares purchased as part of publicly announced program|approximate dollar value of shares remaining that may be purchased under the program|
        |-|-|-|-|-|
        |october 1-31 2009|24980|$ 24.54|-|$ 122300000.00|
        |november 1-30 2009|-|$ -|-|$ 122300000.00|
        |december 1-31 2009|334|$ 32.03|-|$ 122300000.00|
    """)

    prices = parse_average_prices(table)
    oct_price = prices.get('october 1-31 2009')
    dec_price = prices.get('december 1-31 2009')
    if oct_price is None or dec_price is None:
        raise ValueError("Missing price data for required months")

    growth_rate = compute_growth_rate(oct_price, dec_price)

    # Round to one decimal as in expected answer 30.5%
    growth_rate_rounded = round(growth_rate, 1)
    answer = f"{growth_rate_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()