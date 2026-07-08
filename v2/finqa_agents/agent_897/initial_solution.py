import argparse
import re

def extract_numbers_from_row(row: str):
    """Given a markdown table row, extract the numeric values that are not in parentheses.
    We want the final balance at December 31 2007 (the last column)."""
    # Split the row by the pipe symbol and strip whitespace
    parts = [p.strip() for p in row.strip().split('|') if p.strip()]
    if not parts:
        return None
    # The last usable column is the final balance (index -1)
    last_col = parts[-1]
    # The column may contain things like "$ 368.8" or "-45.4 ( 45.4 )"
    # We only care about the number that is NOT inside parentheses.
    # First eliminate the dollar sign and commas
    cleaned = last_col.replace('$', '').replace(',', '')
    # If there are parentheses, they typically enclose the contra (after-tax) amount.
    # We only want the first numeric token that is not inside parentheses.
    # Strategy: search for a number (with optional minus sign and decimal) that is
    #   outside parentheses by scanning left to right until we hit a digit.
    match = re.search(r'(-?\d+\.\d+|-?\d+)', cleaned)
    if match:
        return float(match.group(0))
    return None

SCENARIO_AND_TABLE = r"""
| |balance at december 31 2006|other comprehensive income ( loss )|balance at december 31 2007|
|-|-|-|-|
|foreign currency translation|$ 267.7|$ 101.1|$ 368.8|
|foreign currency hedges|-22.6 ( 22.6 )|-22.8 ( 22.8 )|-45.4 ( 45.4 )|
|unrealized gains ( losses ) on securities|-0.5 ( 0.5 )|-1.4 ( 1.4 )|-1.9 ( 1.9 )|
|unrecognized prior service cost and unrecognized ( gain ) / loss in actuarial assumptions|-35.4 ( 35.4 )|4.2|-31.2 ( 31.2 )|
|accumulated other comprehensive income|$ 209.2|$ 81.1|$ 290.3|
"""


def compute_percentage_loss(table_markdown: str) -> str:
    rows = [r for r in table_markdown.splitlines() if r.startswith('|')]
    translation_row = None
    hedge_row = None
    for r in rows:
        if r.lower().startswith('|foreign currency translation'):
            translation_row = r
        elif r.lower().startswith('|foreign currency hedges'):
            hedge_row = r
    if translation_row is None or hedge_row is None:
        raise ValueError('Required rows not found in the provided table.')

    translation_value = extract_numbers_from_row(translation_row)
    hedge_value = extract_numbers_from_row(hedge_row)

    if translation_value is None or hedge_value is None:
        raise ValueError('Could not extract numeric values from the table.')

    percent_lost = abs(hedge_value) / translation_value * 100
    # Round to 2 decimal places and format with a percent sign
    return f"{percent_lost:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percent of gains lost due to foreign currency hedges.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    answer = compute_percentage_loss(SCENARIO_AND_TABLE)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()