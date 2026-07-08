import argparse
import re

def parse_table(table_str):
    """Parses the markdown like table and returns a dict mapping row title to list of yearly values (floats)."""
    lines = [l.strip() for l in table_str.strip().splitlines() if l.strip()]
    # find header separator line (---) to know where data starts.
    data_lines = []
    in_data = False
    for ln in lines:
        if ln.startswith('|-') or ln.startswith('|---'):
            in_data = True
            continue
        if in_data:
            data_lines.append(ln)
    rows = {}
    for dl in data_lines:
        # remove leading and trailing |
        dl = dl.strip('|')
        cols = [c.strip() for c in dl.split('|')]
        if len(cols) < 2:
            continue
        label = cols[0].lower()
        # convert value strings like "$ -70 ( 70 )" or "$ 8" or "59"
        values = []
        for v in cols[1:]:
            v = v.strip()
            # remove $ and commas and parenthetical comments
            # keep negative sign if present at beginning
            # sometimes format "$ -70 ( 70 )" -> we care about number right after sign or first numeric found
            # use regex to find first -?\d+(
            match = re.search(r'-?\d+', v)
            if match:
                num = int(match.group())
                values.append(num)
        rows[label] = values
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output answer file')
    args = parser.parse_args()

    # Embedding the relevant table as a raw string (taken from scenario description)
    table_str = """
    ||2008|2007|2006|
    |-|-|-|-|
    |unrealized losses on available-for-sale securities|$ -70 ( 70 )|$ -7 ( 7 )|$ 2014|
    |unrealized gains on derivative instruments|19|2014|3|
    |cumulative foreign currency translation|59|70|19|
    |accumulated other comprehensive income|$ 8|$ 63|$ 22|
    """

    rows = parse_table(table_str)

    # Focus on the cumulative foreign currency translation row
    cft_values = rows.get('cumulative foreign currency translation', [])
    if not cft_values:
        raise ValueError('Could not find cumulative foreign currency translation values in table.')

    greatest_amount = max(cft_values)

    # Write answer
    with open(args.output, 'w') as f:
        f.write(str(greatest_amount))

if __name__ == '__main__':
    main()