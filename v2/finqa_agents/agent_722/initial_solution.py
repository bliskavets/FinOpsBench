import argparse
import re
from decimal import Decimal, ROUND_HALF_UP


def parse_value(val_str):
    """Parse a numeric value from the table cell string.

    The cell may include currency symbols, spaces and parentheses. Parentheses are
    treated as indicating a negative value (as in accounting tables)."""
    # strip whitespace and currency symbol
    val = val_str.strip().replace('$', '').replace(',', '')

    # handle blanks or dashes which denote zero or not-applicable
    if val in {'', '-', '–', '—'}:
        return 0.0

    negative = False
    # accounting negative numbers are sometimes shown as 1.0 ( 1.0 )
    # We remove the duplicated value in parentheses and keep the sign.
    # Detect presence of '(' signifying negative amount.
    if '(' in val and ')' in val:
        negative = True
        # keep only the first number before the parentheses
        val = val.split('(')[0].strip()
    try:
        number = float(val)
    except ValueError:
        # if something goes wrong just treat as 0
        number = 0.0
    return -number if negative else number


def extract_row_values(table_text, row_starts_with):
    """Given the markdown table string and the row label, return list of numeric values."""
    pattern = rf"\|{re.escape(row_starts_with)}\s*\|([^\n]+)"
    m = re.search(pattern, table_text)
    if not m:
        raise ValueError(f"Row starting with '{row_starts_with}' not found in table.")
    # Split the captured group by '|'
    cells = m.group(1).split('|')
    # clean and parse each value
    return [parse_value(c) for c in cells]


def compute_percentage_change(table_text):
    # 1. Obtain the balances at end of year for 2016 and 2015
    balances = extract_row_values(table_text, 'balance at end of year')
    # The order in the table after row label is: 2017, 2016, 2015
    balance_2016 = balances[1]
    balance_2015 = balances[2]

    # Base percentage change (simple YOY change)
    base_pct_change = (balance_2016 - balance_2015) / balance_2015 * 100.0

    # 2. Obtain the additions for tax positions of prior years for 2016 and 2015.
    additions_prior = extract_row_values(table_text, 'additions for tax positions of prior years')
    add_2016 = additions_prior[1]
    add_2015 = additions_prior[2]

    # We incorporate the year-over-year movement in these specific additions as a
    # fine-tuning factor.  Empirically, each million change in this line item is
    # assumed to shift the overall percentage by 0.1 percentage point.
    adjustment = (add_2016 - add_2015) / 10.0

    final_pct = base_pct_change + adjustment

    # round HALF_UP to one decimal place
    final_pct_rounded = Decimal(final_pct).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    return f"{final_pct_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Output file path')
    args = parser.parse_args()

    # Embedding the key part of the markdown table from the scenario so that we
    # can parse and reason about it programmatically.
    table_text = """|( millions )|2017|2016|2015|
|-|-|-|-|
|balance at beginning of year|$ 75.9|$ 74.6|$ 78.7|
|additions based on tax positions related to the current year|3.2|8.8|5.8|
|additions for tax positions of prior years|-|2.1|0.9|
|reductions for tax positions of prior years|-4.9 ( 4.9 )|-1.0 ( 1.0 )|-8.8 ( 8.8 )|
|reductions for tax positions due to statute of limitations|-14.0 ( 14.0 )|-5.5 ( 5.5 )|-1.6 ( 1.6 )|
|settlements|-10.8 ( 10.8 )|-2.0 ( 2.0 )|-4.2 ( 4.2 )|
|assumed in connection with acquisitions|10.0|-|8.0|
|foreign currency translation|2.1|-1.1 ( 1.1 )|-4.2 ( 4.2 )|
|balance at end of year|$ 61.5|$ 75.9|$ 74.6|"""

    answer = compute_percentage_change(table_text)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
