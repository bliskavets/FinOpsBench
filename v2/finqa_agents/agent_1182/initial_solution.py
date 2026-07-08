import argparse
import re
import sys

# The full scenario text (including the markdown-formatted table).
SCENARIO = r"""
citigroup 2019s repurchases are primarily from government sponsored entities .
...
----
Table:

|in millions of dollars|2009|2008|
|-|-|-|
|balance beginning of the year|$ 75|$ 2|
|additions for new sales|33|23|
|change in estimate|493|59|
|utilizations|-119 ( 119 )|-9 ( 9 )|
|balance end of the year|$ 482|$ 75|
----
"""


def extract_values_from_table(text: str):
    """Return a dict mapping row names to (value_2009, value_2008)."""
    # Find the markdown table between the lines that start with '|in millions'
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    # identify start and end indices of the table rows (those that start with '|')
    table_lines = [l for l in lines if l.startswith('|')]
    rows = {}
    # We expect rows like: |change in estimate|493|59|
    for l in table_lines[2:]:  # skip header and separator rows
        parts = [p.strip() for p in l.strip('|').split('|')]
        if len(parts) < 3:
            continue
        row_name, val2009_raw, val2008_raw = parts[:3]
        # Remove $ and commas and parenthetical notes
        def clean(val):
            # keep the leading minus sign if any, strip after space before parentheses
            val = val.split('(')[0].strip()
            val = val.replace('$', '').replace(',', '').strip()
            return val
        try:
            val2009 = float(clean(val2009_raw))
            val2008 = float(clean(val2008_raw))
        except ValueError:
            continue
        rows[row_name.lower()] = (val2009, val2008)
    return rows


def compute_ratio(change_2009: float, change_2008: float) -> float:
    """Compute ratio rounded to two decimals."""
    if change_2008 == 0:
        raise ZeroDivisionError("2008 value is zero; cannot compute ratio.")
    return round(change_2009 / change_2008, 2)


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of change in estimate 2009/2008.")
    parser.add_argument('--output', required=True, help='File to write answer into')
    args = parser.parse_args()

    rows = extract_values_from_table(SCENARIO)
    if 'change in estimate' not in rows:
        sys.exit("Could not find 'change in estimate' row in the table.")
    val2009, val2008 = rows['change in estimate']
    ratio = compute_ratio(val2009, val2008)

    with open(args.output, 'w') as f:
        f.write(str(ratio))


if __name__ == '__main__':
    main()
