import argparse
import re

def parse_numeric(value_str: str) -> float:
    """Convert a string like "$ 2163.0" or "-84.7 ( 84.7 )" to float.
    The first numeric token (with optional sign) is returned as float.
    """
    # Remove commas and dollar signs
    cleaned = value_str.replace(',', '').replace('$', '')
    # Find first occurrence of a signed/unsigned number (may contain decimal point)
    match = re.search(r'[-+]?[0-9]*\.?[0-9]+', cleaned)
    if not match:
        raise ValueError(f"No numeric value found in: {value_str}")
    return float(match.group(0))

def extract_values(table_str: str, row_name_substring: str):
    """Locate the row that contains row_name_substring (case-insensitive) and
    return a dict mapping column names to the parsed numeric values."""
    lines = [line.strip() for line in table_str.strip().splitlines() if line.strip()]
    # Identify header row (after the first '|')
    header_line = None
    for l in lines:
        if l.startswith('|') and 'in millions' in l.lower():
            header_line = l
            break
    if header_line is None:
        raise ValueError('Header row not found')
    header_cols = [col.strip() for col in header_line.strip('|').split('|')]
    # Build mapping from row label to list of values
    for l in lines:
        if not l.startswith('|') or 'in millions' in l.lower():
            continue
        cols = [c.strip() for c in l.strip('|').split('|')]
        if len(cols) != len(header_cols):
            continue  # skip malformed
        row_label = cols[0].lower()
        if row_name_substring.lower() in row_label:
            # Map column name to value for non-label columns
            values = {header_cols[i]: cols[i] for i in range(1, len(cols))}
            # Parse the numeric strings
            parsed = {col: parse_numeric(val) for col, val in values.items()}
            return parsed
    raise ValueError(f"Row containing '{row_name_substring}' not found")

def compute_percentage_change(old: float, new: float) -> float:
    return (new - old) / old * 100

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Multiline string containing the table (as presented in the scenario)
    table_str = """
    |in millions|fiscal year 2018|fiscal year 2017|fiscal year 2016|
    |-|-|-|-|
    |net earnings including earnings attributable to redeemable and noncontrollinginterests|$ 2163.0|$ 1701.1|$ 1736.8|
    |depreciation and amortization|618.8|603.6|608.1|
    |after-taxearnings from joint ventures|-84.7 ( 84.7 )|-85.0 ( 85.0 )|-88.4 ( 88.4 )|
    |distributions of earnings from joint ventures|113.2|75.6|75.1|
    |stock-based compensation|77.0|95.7|89.8|
    |deferred income taxes|-504.3 ( 504.3 )|183.9|120.6|
    |pension and other postretirement benefit plan contributions|-31.8 ( 31.8 )|-45.4 ( 45.4 )|-47.8 ( 47.8 )|
    |pension and other postretirement benefit plan costs|4.6|35.7|118.1|
    |divestitures loss ( gain )|-|13.5|-148.2 ( 148.2 )|
    |restructuring impairment and other exit costs|126.0|117.0|107.2|
    |changes in current assets and liabilities excluding the effects of acquisitions anddivestitures|542.1|-194.2 ( 194.2 )|298.5|
    |other net|-182.9 ( 182.9 )|-86.3 ( 86.3 )|-105.6 ( 105.6 )|
    |net cash provided by operating activities|$ 2841.0|$ 2415.2|$ 2764.2|
    """

    values = extract_values(table_str, 'net earnings including earnings attributable to redeemable')
    earnings_2018 = values['fiscal year 2018']
    earnings_2017 = values['fiscal year 2017']

    pct_change = compute_percentage_change(earnings_2017, earnings_2018)
    # Round to one decimal place to match expected answer format
    answer = f"{pct_change:.1f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()