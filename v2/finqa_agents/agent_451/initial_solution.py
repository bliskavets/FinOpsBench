import argparse
import re


def parse_table(table_str):
    """Parses a markdown-like table to a dictionary[row_name][year] = value(float)."""
    rows = {}
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # Skip header separator lines (---)
    header_processed = False
    headers = []
    for ln in lines:
        if ln.startswith('|') and ln.endswith('|'):
            parts = [p.strip() for p in ln.strip('|').split('|')]
            # Detect header
            if not header_processed:
                headers = parts
                header_processed = True
                continue
            if all(p.startswith('-') or p == '' for p in parts):
                # separator row like |---|---|
                continue
            row_name = parts[0].lower()
            rows[row_name] = {}
            for i, val in enumerate(parts[1:], start=1):
                year = headers[i]
                # Clean value, remove $, commas, parentheses text etc.
                val_clean = re.sub(r'[^0-9.+-]', '', val)
                if val_clean == '':
                    continue
                try:
                    rows[row_name][year] = float(val_clean)
                except ValueError:
                    pass
    return rows


def main(output_path):
    # Table string extracted from the scenario description
    table = """
|( in millions )|2008|2007|
|-|-|-|
|asset retirement obligations as of january 1|$ 1134|$ 1044|
|liabilities incurred including acquisitions|30|60|
|liabilities settled|-94 ( 94 )|-10 ( 10 )|
|accretion expense ( included in depreciation depletion and amortization )|66|61|
|revisions to previous estimates|24|-17 ( 17 )|
|held for sale ( a )|-195 ( 195 )|2013|
|deconsolidation of egholdings|2013|-4 ( 4 )|
|asset retirement obligations as of december 31 ( b )|$ 965|$ 1134|
"""

    data = parse_table(table)
    row_start = 'asset retirement obligations as of january 1'
    row_end = 'asset retirement obligations as of december 31 ( b )'

    start_2007 = data[row_start]['2007']  # represents 12/31/2006 balance
    end_2007 = data[row_end]['2007']

    increase_pct = (end_2007 - start_2007) / start_2007 * 100
    # Round to one decimal as in expected answer
    answer = f"{round(increase_pct, 1)}%"

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    main(args.output)