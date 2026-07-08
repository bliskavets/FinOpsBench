import argparse, sys, re, textwrap
from io import StringIO

TABLE_MD = textwrap.dedent("""
||2008|2007|2006|
|-|-|-|-|
|weighted average shares outstanding for basic net earnings per share|227.3|235.5|243.0|
|effect of dilutive stock options and other equity awards|1.0|2.0|2.4|
|weighted average shares outstanding for diluted net earnings per share|228.3|237.5|245.4|
""")


def _parse_markdown_table(md: str):
    """Very small markdown table parser that returns a list of rows (each a list of cells)."""
    rows = []
    for line in md.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue
        # ignore separator row (|---)
        if set(line.replace('|', '').strip()) <= {'-', ':'}:
            continue
        # split and remove the first empty token because markdown tables can start with '|'
        parts = [cell.strip() for cell in line.split('|')]
        if parts and parts[0] == '':
            parts = parts[1:]
        if parts and parts[-1] == '':
            parts = parts[:-1]
        rows.append(parts)
    return rows


def compute_percent_change():
    rows = _parse_markdown_table(TABLE_MD)
    # First row is header; we need indices for 2008 column
    header = rows[0]
    try:
        idx_2008 = header.index('2008')
    except ValueError:
        raise RuntimeError('2008 column not found in table header')

    basic = diluted = None
    for row in rows[1:]:  # skip header row
        label = row[0].lower()
        if 'basic' in label and 'diluted' not in label:
            basic = float(row[idx_2008])
        elif 'diluted' in label:
            diluted = float(row[idx_2008])
    if basic is None or diluted is None:
        raise RuntimeError('Could not locate required numbers in the table')

    percent_change = (diluted - basic) / basic * 100
    # Round to two decimals as in answer format
    return f"{percent_change:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file where the answer will be written')
    args = parser.parse_args()

    answer = compute_percent_change()
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()