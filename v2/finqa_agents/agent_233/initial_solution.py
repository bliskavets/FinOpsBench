import argparse
import re

def extract_values(table_str):
    """Extract 2009 and 2008 values for the row beginning with
    'asset retirement obligations as of december 31'"""
    for line in table_str.splitlines():
        # Remove leading/trailing spaces and the markdown table pipes
        clean_line = line.strip().strip('|').strip()
        if not clean_line:
            continue
        # columns are separated by '|'
        columns = [c.strip() for c in clean_line.split('|')]
        # We expect at least 3 columns: description, 2009, 2008
        if len(columns) < 3:
            continue
        description = columns[0].lower()
        if description.startswith('asset retirement obligations as of december 31'):
            # remove any symbols like $ and commas, parentheses, spaces
            def parse_money(val):
                val = val.replace('$', '').replace(',', '').strip()
                # remove anything after first space to discard comments like "( a )"
                val = val.split()[0]
                try:
                    return float(val)
                except ValueError:
                    return None
            val_2009 = parse_money(columns[1])
            val_2008 = parse_money(columns[2])
            return val_2009, val_2008
    raise ValueError('Desired row not found')


def compute_percentage_increase(new, old):
    return ((new - old) / old) * 100.0


def format_percentage(value):
    # round to one decimal place following typical financial reporting
    return f"{value:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Initial solution for percentage increase computation")
    parser.add_argument('--output', required=True, help='Output file to write the answer')
    args = parser.parse_args()

    # Embedded markdown representation of the table from the scenario
    table_str = """
|( in millions )|2009|2008|
|-|-|-|
|asset retirement obligations as of january 1|$ 965|$ 1134|
|liabilities incurred including acquisitions|14|30|
|liabilities settled|-65 ( 65 )|-94 ( 94 )|
|accretion expense ( included in depreciation depletion and amortization )|64|66|
|revisions to previous estimates|124|24|
|held for sale|-|-195 ( 195 )|
|asset retirement obligations as of december 31 ( a )|$ 1102|$ 965|
"""

    val_2009, val_2008 = extract_values(table_str)
    percentage_increase = compute_percentage_increase(val_2009, val_2008)
    answer = format_percentage(percentage_increase)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()