import argparse
import re

def parse_table(table_str):
    """Parse markdown table string into list of dicts with keys 'item','2015','2014'"""
    rows = []
    for line in table_str.strip().splitlines():
        # ignore header and separator
        line = line.strip()
        if not line or line.startswith('|-') or line.startswith('|as of'):  # header row handled separately
            continue
        # expecting |col1|col2|col3|
        if line.startswith('|'):
            parts = [cell.strip() for cell in line.split('|')[1:-1]]  # drop empty first and last element
            if len(parts) >= 3:
                item, val2015, val2014 = parts[0], parts[1], parts[2]
                # remove $ and commas and whitespace
                val2015_clean = re.sub(r'[^0-9.-]', '', val2015)
                val2014_clean = re.sub(r'[^0-9.-]', '', val2014)
                try:
                    val2015_num = float(val2015_clean) if val2015_clean else None
                except ValueError:
                    val2015_num = None
                try:
                    val2014_num = float(val2014_clean) if val2014_clean else None
                except ValueError:
                    val2014_num = None
                rows.append({'item': item.lower().strip(), '2015': val2015_num, '2014': val2014_num})
    return rows

def compute_percentage_change(current, previous):
    """Compute percentage change from previous to current, returned as float percent"""
    if previous == 0 or previous is None or current is None:
        raise ValueError("Invalid values for percentage change computation")
    return (current - previous) / previous * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The markdown table from the scenario
    table_markdown = """
|as of december 31|2015|2014|
|-|-|-|
|5.00% ( 5.00 % ) senior notes due september 2020|599|599|
|4.75% ( 4.75 % ) senior notes due 2045|598|2014|
|3.50% ( 3.50 % ) senior notes due june 2024|597|597|
|4.60% ( 4.60 % ) senior notes due june 2044|549|549|
|2.875% ( 2.875 % ) senior notes due may 2026 ( eur 500m )|545|605|
|8.205% ( 8.205 % ) junior subordinated notes due january 2027|521|521|
|3.125% ( 3.125 % ) senior notes due may 2016|500|500|
|2.80% ( 2.80 % ) senior notes due 2021|399|2014|
|4.00% ( 4.00 % ) senior notes due november 2023|349|349|
|6.25% ( 6.25 % ) senior notes due september 2040|298|298|
|4.76% ( 4.76 % ) senior notes due march 2018 ( cad 375m )|271|322|
|4.45% ( 4.45 % ) senior notes due may 2043|249|248|
|4.25% ( 4.25 % ) senior notes due december 2042|196|196|
|3.50% ( 3.50 % ) senior notes due september 2015|2014|599|
|commercial paper|50|168|
|other|16|31|
|total debt|5737|5582|
|less short-term and current portion of long-term debt|562|783|
|total long-term debt|$ 5175|$ 4799|
"""

    rows = parse_table(table_markdown)
    # find total debt row
    total_row = next((row for row in rows if row['item'] == 'total debt'), None)
    if total_row is None:
        raise RuntimeError("Total debt row not found in table")

    pct_change = compute_percentage_change(total_row['2015'], total_row['2014'])
    # Round to one decimal place as in expected answer 2.8%
    pct_change_rounded = round(pct_change, 1)
    answer = f"{pct_change_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
