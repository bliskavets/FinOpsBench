import argparse
import re

def parse_table(table_str):
    """Parse the markdown-like table and return list of dicts."""
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]
    # first two lines are header and separator
    headers = [h.strip() for h in lines[0].split('|') if h.strip()]
    data_rows = lines[2:]  # skip header and separator
    rows = []
    for row in data_rows:
        cols = [c.strip() for c in row.split('|') if c.strip()]
        if len(cols) != len(headers):
            continue
        rows.append(dict(zip(headers, cols)))
    return rows


def dollars_to_number(val):
    """Convert value like '$ 6,226' or '$ 6226' to float (millions)."""
    val = val.replace('$', '').replace(',', '').strip()
    try:
        return float(val)
    except ValueError:
        # maybe there are parentheses or percentage signs; remove non-digit/period
        num = re.sub(r'[^0-9.]+', '', val)
        return float(num) if num else 0.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Scenario-provided table (embedded for deterministic computation)
    table_markdown = """
    |year|gallons|average price pergallon|aircraft fuel expense|percent of total mainline operating expenses|
    |-|-|-|-|-|
    |2015|3611|$ 1.72|$ 6226|21.6% ( 21.6 % )|
    |2014|3644|2.91|10592|33.2% ( 33.2 % )|
    """

    rows = parse_table(table_markdown)
    fuel_2015 = None
    for row in rows:
        if row['year'] == '2015':
            fuel_2015 = dollars_to_number(row['aircraft fuel expense'])
            break
    if fuel_2015 is None:
        raise ValueError('2015 fuel expense not found')

    # From scenario description: each 1 cent/gal increase => +$44 million in 2016 expense
    incremental_cost_millions = 44.0

    # Percentage increase relative to 2015 expense
    pct_increase = (incremental_cost_millions / fuel_2015) * 100.0

    # Round to two decimal places as in correct answer
    answer = f"{pct_increase:.2f}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
