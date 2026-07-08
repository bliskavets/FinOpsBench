import argparse
import re

SCENARIO_AND_TABLE = r"""
||2011|2012|2013|2014|2015|2016|
|-|-|-|-|-|-|-|
|jkhy|100.00|116.62|161.33|206.53|228.24|312.11|
|peer group|100.00|107.65|126.89|174.28|219.46|251.24|
|s&p 500|100.00|105.45|127.17|158.46|170.22|177.02|
"""

def extract_table_rows(table_markdown:str):
    """Parses a tiny markdown table into a list of rows, each row is list of cells."""
    rows = []
    for line in table_markdown.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # ignore other lines
        # Skip the markdown separator row containing only hyphens after first two pipes
        if re.fullmatch(r"\|[-|]+\|", line):
            continue
        cells = [c.strip() for c in line.split('|')[1:-1]]  # skip first and last empty split
        rows.append(cells)
    return rows

def get_s_and_p_return_2012(table_markdown:str) -> str:
    table_rows = extract_table_rows(table_markdown)
    header = table_rows[0]
    # Find index of 2012 column in header
    try:
        idx_2012 = header.index('2012')
    except ValueError:
        raise RuntimeError('2012 column not found in header')

    # Locate row for s&p 500 (case insensitive, ignore spaces and punctuation)
    target_row = None
    for row in table_rows:
        label = row[0].lower().replace(' ', '').replace('&', '').replace(".", '')
        if label.startswith('sp500') or label == 'sp500':
            target_row = row
            break
        if 's&p' in row[0].lower():
            target_row = row
            break
    if target_row is None:
        raise RuntimeError('S&P 500 row not found')

    value_2012 = float(target_row[idx_2012])
    # Total return relative to 2011 baseline (100)
    total_return = value_2012 - 100.0
    # Format with two decimals, but strip trailing zeros and dot if unnecessary
    answer = f"{total_return:.2f}".rstrip('0').rstrip('.')
    return answer

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    answer = get_s_and_p_return_2012(SCENARIO_AND_TABLE)
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()