import argparse
import re


def parse_table(table_str):
    """Parses the markdown style table and returns a mapping from date string to the
    float value of the Global Payments column."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # keep only data rows that start with '|'
    data_rows = [ln for ln in lines if ln.startswith('|') and not ln.startswith('||')]

    mapping = {}
    for row in data_rows:
        # remove leading and trailing '|'
        row_clean = row.strip('|')
        cols = [c.strip() for c in row_clean.split('|')]
        if len(cols) < 2:
            continue  # malformed
        date = cols[0].lower()  # normalise for easy lookup
        val_str = cols[1]
        # remove $ , and spaces
        val_str = val_str.replace('$', '').replace(',', '').strip()
        if val_str:
            try:
                val = float(val_str)
            except ValueError:
                continue
            mapping[date] = val
    return mapping


def compute_total_return(initial_investment, start_date, end_date, mapping):
    start_key = start_date.lower()
    end_key = end_date.lower()
    if start_key not in mapping or end_key not in mapping:
        raise ValueError("Required dates not found in the table data")

    start_val = mapping[start_key]
    end_val = mapping[end_key]

    # total return meaning profit (not final value): investment * (ratio - 1)
    total_return = initial_investment * (end_val / start_val - 1)
    return int(round(total_return))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_str = """
|may 31 2012|$ 100.00|$ 100.00|$ 100.00|
|may 31 2013|113.10|127.28|115.12|
|may 31 2014|161.90|153.30|142.63|
|may 31 2015|246.72|171.40|169.46|
|may 31 2016|367.50|174.34|174.75|
|december 31 2016|328.42|188.47|194.08|
|december 31 2017|474.52|229.61|269.45|
"""

    mapping = parse_table(table_str)

    initial_investment = 1_000_000  # $1,000,000
    start_date = 'may 31 2012'
    end_date = 'may 31 2015'

    answer = compute_total_return(initial_investment, start_date, end_date, mapping)

    with open(args.output, 'w') as f:
        f.write(str(answer))


if __name__ == '__main__':
    main()