import argparse, re, textwrap, json, os

def parse_table_sum(table_md: str) -> int:
    total_shares = 0
    for line in table_md.splitlines():
        line = line.strip()
        # Only process table body lines that start with a pipe and are not header/ separator lines
        if not line.startswith('|'):
            continue
        # skip separator line containing only dashes
        if set(line.replace('|', '').strip()) <= {'-', ' '}:
            continue
        # split columns
        cols = [c.strip() for c in line.split('|')[1:-1]]  # first and last are empty after split
        if not cols:
            continue
        period_col = cols[0].lower()
        if period_col.startswith('total'):
            # we are done – ignore the total row (or continue if we need all rows)
            continue
        # column 2 (index 1) contains number of shares purchased – remove commas and non-digit chars
        shares_str_raw = cols[1]
        shares_numeric = re.sub(r'[^0-9]', '', shares_str_raw)
        if shares_numeric:
            total_shares += int(shares_numeric)
    return total_shares

def main():
    parser = argparse.ArgumentParser(description="Compute average shares repurchased per month for the quarter ending Dec 31, 2016.")
    parser.add_argument('--output', required=True, help='Path to file where the answer will be written')
    args = parser.parse_args()

    # The markdown table extracted from the scenario description (excluding the explanatory prose)
    table_md = textwrap.dedent("""
    |period ( a )|total number of shares purchased|average price paid per share|total number of shares purchased as part of publicly announced plans or programs ( b )|amount available for future share repurchases under the plans or programs ( b ) ( in millions )|
    |-|-|-|-|-|
    |september 26 2016 2013 october 30 2016|1294018|$ 235.56|1293734|$ 4015|
    |october 31 2016 2013 november 27 2016|712100|$ 254.42|711974|$ 3834|
    |november 28 2016 2013 december 31 2016|1281651|$ 259.81|1270668|$ 3504|
    |total|3287769 ( c )|$ 249.09|3276376||
    """)

    total_shares = parse_table_sum(table_md)
    months = 3  # quarter (3 months)
    average_shares = total_shares // months  # integer division – result expected to be whole number

    # Write the answer
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, 'w') as f:
        f.write(str(average_shares))

if __name__ == '__main__':
    main()
