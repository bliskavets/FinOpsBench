import argparse
import re


def parse_average_prices(table_str):
    """Extract average price paid per share values from markdown table string.
    Returns list of floats."""
    # Split by lines, skip header lines starting with |-
    lines = [line.strip() for line in table_str.strip().split('\n') if line.strip()]
    prices = []
    for line in lines:
        if line.startswith('|') and not line.startswith('|-'):
            # columns separated by |, strip leading/trailing |
            cols = [c.strip() for c in line.strip('|').split('|')]
            # Expect at least 3rd column average price
            if len(cols) < 3:
                continue
            avg_price_raw = cols[2]
            # Remove $ and commas and spaces
            avg_price_num = re.sub(r'[^0-9.]+', '', avg_price_raw)
            if avg_price_num:
                try:
                    prices.append(float(avg_price_num))
                except ValueError:
                    pass
    return prices


def compute_range(prices):
    """Return range (max - min) rounded to 2 decimals as string."""
    if not prices:
        return "0"
    rng = max(prices) - min(prices)
    # Ensure 2 decimal places matching 4.97 format
    return f"{rng:.2f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_str = """
|2012 period ( a )|total sharespurchased ( b )|averagepricepaid pershare|total sharespurchased aspartofpubliclyannouncedprograms ( c )|maximumnumber ofshares thatmay yet bepurchasedundertheprograms ( c )|
|-|-|-|-|-|
|october 1 2013 31|13|$ 60.05||22552|
|november 1 2013 30|750|$ 55.08|750|21802|
|december 1 2013 31|292|$ 55.74|251|21551|
|total|1055|$ 55.32|1001||
"""

    prices = parse_average_prices(table_str)
    answer = compute_range(prices)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()