import argparse
import re

SCENARIO = """
discussion and analysis of financial condition and results of operations 2014liquidity and capital resources 2014 factors affecting sources of liquidity . 201d recent sales of unregistered securities during the year ended december 31 , 2005 , we issued an aggregate of 4670335 shares of our class a common stock upon conversion of $ 57.1 million principal amount of our 3.25% ( 3.25 % ) notes .
pursuant to the terms of the indenture , the holders of the 3.25% ( 3.25 % ) notes received 81.808 shares of class a common stock for every $ 1000 principal amount of notes converted .
...
----
Table:

|period|total number of shares purchased ( 1 )|average price paid per share|total number of shares purchased as part of publicly announced plans or programs ( 1 )|approximate dollar value of shares that may yet be purchased under the plans or programs ( in millions )|
|-|-|-|-|-|
|11/17/05 2013 11/30/05|874306|$ 26.25|874306|$ 727.0|
|12/1/05 2013 12/31/05|1962213|$ 27.29|1962213|$ 673.4|
|total fourth quarter|2836519|$ 26.97|2836519|$ 673.4|
----
"""


def parse_table_from_scenario(text: str):
    """Extract rows from the markdown like table present in the scenario."""
    lines = text.splitlines()
    in_table = False
    table_lines = []
    for line in lines:
        if line.strip().startswith('|period'):  # header row
            in_table = True
            table_lines.append(line)
            continue
        if in_table:
            if line.strip().startswith('----') or not line.strip():
                break
            table_lines.append(line)
    # strip the header and separator row (second row with dashes)
    if len(table_lines) < 3:
        return []
    header = table_lines[0].strip().split('|')[1:-1]  # drop first and last empty due to leading and trailing |
    data_rows = []
    for row in table_lines[2:]:  # skip header and separator
        parts = row.strip().split('|')[1:-1]
        if len(parts) != len(header):
            continue  # skip malformed
        row_dict = {h.strip(): p.strip() for h, p in zip(header, parts)}
        data_rows.append(row_dict)
    return data_rows


def extract_cash_used_nov_2005(rows):
    """Compute the cash used for stock repurchase for November 2005 (in millions)."""
    total_cash = 0.0
    for r in rows:
        period = r['period']
        # identify november 2005 rows (any part of period containing '/05' and month 11)
        if re.search(r'11/\d{1,2}/05', period):
            shares_str = r['total number of shares purchased ( 1 )']
            price_str = r['average price paid per share']
            try:
                shares = int(shares_str.replace(',', ''))
                price = float(price_str.replace('$', '').strip())
            except ValueError:
                continue
            cash = shares * price  # dollars
            total_cash += cash
    # convert to millions
    total_millions = total_cash / 1_000_000
    # round to one decimal as appears in document (23.0)
    return round(total_millions, 1)


def main(output_path: str):
    rows = parse_table_from_scenario(SCENARIO)
    answer = extract_cash_used_nov_2005(rows)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(str(answer))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Initial solution for finance QA')
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()
    main(args.output)