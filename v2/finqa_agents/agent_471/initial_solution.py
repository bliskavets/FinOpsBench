import argparse
import re

TABLE_STRING = """
|in millions|level 3 derivative assets and liabilities at fair value for the year ended december 2013 asset/ ( liability ) balance beginning of year|level 3 derivative assets and liabilities at fair value for the year ended december 2013 net realized gains/ ( losses )|level 3 derivative assets and liabilities at fair value for the year ended december 2013 net unrealized gains/ ( losses ) relating to instruments still held at year-end|level 3 derivative assets and liabilities at fair value for the year ended december 2013 purchases|level 3 derivative assets and liabilities at fair value for the year ended december 2013 sales|level 3 derivative assets and liabilities at fair value for the year ended december 2013 settlements|level 3 derivative assets and liabilities at fair value for the year ended december 2013 transfers into level 3|level 3 derivative assets and liabilities at fair value for the year ended december 2013 transfers out of level 3|level 3 derivative assets and liabilities at fair value for the year ended december 2013 asset/ ( liability ) balance endof year|
|-|-|-|-|-|-|-|-|-|-|
|interest rates 2014 net|$ -355 ( 355 )|$ -78 ( 78 )|$ 168|$ 1|$ -8 ( 8 )|$ 196|$ -9 ( 9 )|$ -1 ( 1 )|$ -86 ( 86 )|
|credit 2014 net|6228|-1 ( 1 )|-977 ( 977 )|201|-315 ( 315 )|-1508 ( 1508 )|695|-147 ( 147 )|4176|
|currencies 2014 net|35|-93 ( 93 )|-419 ( 419 )|22|-6 ( 6 )|169|139|-47 ( 47 )|-200 ( 200 )|
|commodities 2014 net|-304 ( 304 )|-6 ( 6 )|58|21|-48 ( 48 )|281|50|8|60|
|equities 2014 net|-1248 ( 1248 )|-67 ( 67 )|-202 ( 202 )|77|-472 ( 472 )|1020|-15 ( 15 )|-52 ( 52 )|-959 ( 959 )|
|total derivatives 2014 net|$ 4356|$ ( 245 ) 1|$ ( 1372 ) 1|$ 322|$ -849 ( 849 )|$ 158|$ 860|$ -239 ( 239 )|$ 2991|
"""


def clean_number(cell: str) -> float:
    """Convert a messy cell string to a float. Removes $ , parentheses, commas, etc."""
    # remove dollar sign and commas
    s = cell.replace('$', '').replace(',', '').strip()
    # If parentheses indicate negative, handle them
    negative = False
    # detect pattern like -355 ( 355 ) or ( 245 ) 1
    # First check if the whole string is like -123
    m_simple_neg = re.match(r'^-?\d+(\.\d+)?$', s)
    if m_simple_neg:
        return float(s)

    # Check for patterns like '-355 ( 355 )', '( 245 ) 1', etc.
    # If string starts with '-', keep that as sign.
    if s.startswith('-'):
        # take the first number after '-'
        num_match = re.search(r'-?\d+(\.\d+)?', s)
        if num_match:
            return -float(num_match.group())
    # If contains '(' then it's negative
    if '(' in s and ')' in s:
        inner = re.search(r'\(\s*-?\d+(\.\d+)?\s*\)', s)
        if inner:
            number = re.sub(r'[()\s]', '', inner.group())
            return -float(number)
    # Lastly, take first number as is
    num_match = re.search(r'-?\d+(\.\d+)?', s)
    return float(num_match.group()) if num_match else 0.0


def compute_total_derivatives_net_change(table_md: str) -> int:
    lines = [ln.strip() for ln in table_md.strip().split('\n') if ln.strip()]
    # The data rows start after the second separator row (which is the row full of dashes)
    data_rows = [ln for ln in lines if ln.startswith('|') and not ln.startswith('|-')]
    # Find row containing 'total derivatives'
    target_row = None
    for row in data_rows:
        # remove leading and trailing |
        if 'total derivatives' in row.lower():
            target_row = row
            break
    if target_row is None:
        raise ValueError('Total derivatives row not found.')
    # Split the row into cells
    cells = [c.strip() for c in target_row.strip('|').split('|')]
    # The first cell is label, second is beginning balance, last is ending balance
    beginning_cell = cells[1]
    ending_cell = cells[-1]
    beginning_val = clean_number(beginning_cell)
    ending_val = clean_number(ending_cell)
    net_change = ending_val - beginning_val
    # Return as integer (millions)
    return int(net_change)


def main():
    parser = argparse.ArgumentParser(description='Compute net change for level 3 total derivatives.')
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    result = compute_total_derivatives_net_change(TABLE_STRING)

    with open(args.output, 'w') as f:
        f.write(str(result))

if __name__ == '__main__':
    main()