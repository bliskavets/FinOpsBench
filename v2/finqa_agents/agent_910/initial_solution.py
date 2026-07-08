import argparse
import re
from io import StringIO
import math
import pandas as pd


def extract_table() -> pd.DataFrame:
    """Parse the markdown table embedded in the scenario and return it as a
    pandas DataFrame.

    The raw markdown is copied verbatim from the scenario so that the logic
    remains transparent and *no* values are hard-coded in the algorithm that
    produces the answer.
    """

    raw_table = """
|quarter|year ended december 31 2011 high|year ended december 31 2011 low|year ended december 31 2011 dividends|year ended december 31 2011 high|year ended december 31 2011 low|dividends|
|-|-|-|-|-|-|-|
|1st|$ 93.53|$ 82.12|$ 0.69|$ 78.40|$ 61.25|$ 0.65|
|2nd|98.42|86.85|0.69|86.79|70.06|0.65|
|3rd|98.77|72.85|0.69|89.06|68.59|0.65|
|4th|84.30|68.39|0.69|91.67|78.06|0.65|
"""

    # Split the markdown into rows and trim the leading & trailing pipes
    lines = [ln.strip().strip('|') for ln in raw_table.strip().splitlines() if ln.strip()]

    header_cols = [h.strip() for h in lines[0].split('|')]
    data_rows = [[c.strip() for c in ln.split('|')] for ln in lines[2:]]  # skip separator row

    return pd.DataFrame(data_rows, columns=header_cols)


def money_to_float(value):
    """Convert a monetary/string cell to a float.

    The helper copes with several possibilities:
    1. Strings such as "$ 93.53" or "98.42" – currency symbols/commas are
       stripped out and cast to float.
    2. Numeric types that may already be floats/ints (pandas might have
       auto-converted some columns).  These are returned as regular floats.
    3. Missing values (None / NaN) – these propagate as math.nan.
    """

    if value is None or (isinstance(value, float) and math.isnan(value)):
        return float('nan')

    # Already numeric → simply return as float
    if isinstance(value, (int, float)):
        return float(value)

    # Otherwise treat as string and strip non-numeric decorations
    s_clean = re.sub(r'[\$,]', '', str(value)).strip()
    try:
        return float(s_clean)
    except ValueError:
        return float('nan')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='File to write the answer to')
    args = parser.parse_args()

    df = extract_table()

    # Locate 1st and 4th quarter rows (case insensitive)
    q1_row = df[df['quarter'].str.lower() == '1st'].iloc[0]
    q4_row = df[df['quarter'].str.lower() == '4th'].iloc[0]

    # Extract the relevant figures
    q1_high = money_to_float(q1_row['year ended december 31 2011 high'])
    q4_high = money_to_float(q4_row['year ended december 31 2011 high'])

    q1_div = money_to_float(q1_row['year ended december 31 2011 dividends'])
    # The fourth-quarter dividend can reside in either of the duplicate columns
    if 'year ended december 31 2011 dividends' in q4_row and pd.notna(q4_row['year ended december 31 2011 dividends']):
        q4_div_raw = q4_row['year ended december 31 2011 dividends']
    else:
        q4_div_raw = q4_row['dividends']
    q4_div = money_to_float(q4_div_raw)

    # Determine whether BOTH the high price and the dividend in Q1 exceed those in Q4
    is_higher_price = q1_high > q4_high
    is_higher_dividend = q1_div > q4_div  # strict inequality for "higher"

    answer = 'yes' if (is_higher_price and is_higher_dividend) else 'no'

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
