import argparse
import textwrap

def parse_table():
    """Return a dict of year->amount (int representing dollars). The data is taken from the scenario table."""
    table_raw = textwrap.dedent("""
        year ending december 31,  amount
        2008                     $ 526768
        2009                     478269
        2010                     778320
        2011                     1071195
        2012                     609546
        thereafter               5473734
    """)
    lines = [ln.strip() for ln in table_raw.strip().splitlines() if ln.strip()]
    header, *rows = lines
    data = {}
    for row in rows:
        # split by two or more spaces
        parts = [p for p in row.split() if p]
        year = parts[0]
        # join the rest back to capture amounts that may include $ and commas
        amount_str = ''.join(parts[1:])  # remove spaces
        # strip potential dollar sign and commas
        amount_clean = amount_str.replace('$', '').replace(',', '')
        # only numeric part
        amount_int = int(''.join(ch for ch in amount_clean if ch.isdigit()))
        data[year] = amount_int
    return data


def main(output_path: str):
    data = parse_table()
    amount_2008 = data['2008']
    amount_2009 = data['2009']
    answer = 'yes' if amount_2008 > amount_2009 else 'no'
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Compute whether 2008 principal payments exceeded 2009 payments.')
    parser.add_argument('--output', required=True, help='Path to output file to write the answer.')
    args = parser.parse_args()
    main(args.output)