import argparse
import json
import re


def parse_table(table_str):
    """Parses the markdown-like table into a dict of {row_header: [col2017, col2016, col2015]}"""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # detect header separator line index (line starting with |-)
    header_line_idx = None
    for idx, ln in enumerate(lines):
        if ln.startswith('|-'):
            header_line_idx = idx
            break
    if header_line_idx is None:
        raise ValueError("Separator not found in table text")

    # columns names are in line header_line_idx-1, but not needed here

    data = {}
    for ln in lines[header_line_idx + 1:]:
        if not ln.startswith('|'):
            continue
        # split by '|', ignore first and last empty due to leading/trailing pipe
        parts = [p.strip() for p in ln.split('|')[1:-1]]
        if len(parts) != 4:
            continue  # skip malformed
        row_name, val2017, val2016, val2015 = parts
        # remove anything that is not digit from numeric strings
        def clean(v):
            v = re.sub(r'[^0-9\-]', '', v)
            return int(v) if v else None
        data[row_name.lower()] = [clean(val2017), clean(val2016), clean(val2015)]
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The relevant section of the scenario containing the table.
    table_text = """
| |2017|2016|2015|
|-|-|-|-|
|beginning balance|$ 383221|$ 506127|$ 463018|
|increase ( 1 )|67333|37221|146602|
|decrease ( 2 )|-13687 ( 13687 )|-12667 ( 12667 )|-4315 ( 4315 )|
|other ( 3 )|29554|-147460 ( 147460 )|-99178 ( 99178 )|
|ending balance|$ 466421|$ 383221|$ 506127|
"""

    data = parse_table(table_text)
    beginning_balances = data.get('beginning balance')
    if beginning_balances is None:
        raise ValueError("Beginning balance row not found in table")

    highest_value = max([v for v in beginning_balances if v is not None])

    # write the answer as a string
    with open(args.output, 'w') as f:
        f.write(str(highest_value))


if __name__ == '__main__':
    main()