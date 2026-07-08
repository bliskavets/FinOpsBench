import argparse
import re


def parse_table(table_str):
    """Parse markdown-like table string into list of rows (list of cells)."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # keep only lines that start with '|'
    lines = [ln for ln in lines if ln.startswith('|')]
    rows = []
    for ln in lines:
        # strip leading and trailing '|'
        cells = [cell.strip() for cell in ln.strip('|').split('|')]
        rows.append(cells)
    return rows


def extract_payments_2013(rows):
    """Given parsed rows, return tuple(one_notch_2013, two_notch_2013) as int (millions)."""
    header = rows[0]  # ["in millions", "as of december 2013", "as of december 2012"]
    # find the index for 2013 column (should be 1)
    col_2013 = 1 if '2013' in header[1].lower() else None
    if col_2013 is None:
        raise ValueError("2013 column not found in header")

    one_notch_val = None
    two_notch_val = None

    money_regex = re.compile(r'[\$\s]*([0-9.,]+)')

    for row in rows[2:]:  # skip header and separator
        descriptor = row[0].lower()
        value_cell = row[col_2013]
        match = money_regex.match(value_cell)
        if not match:
            continue
        numeric = match.group(1).replace(',', '')
        try:
            value_int = int(float(numeric))  # safe conversion
        except ValueError:
            continue
        if 'one-notch' in descriptor:
            one_notch_val = value_int
        elif 'two-notch' in descriptor:
            two_notch_val = value_int

    if one_notch_val is None or two_notch_val is None:
        raise ValueError("Required rows not found in table")

    return one_notch_val, two_notch_val


def compute_difference(one_notch, two_notch):
    return two_notch - one_notch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The relevant markdown-like table extracted from the scenario description.
    table_str = """
|in millions|as of december 2013|as of december 2012|
|-|-|-|
|additional collateral or termination payments for a one-notch downgrade|$ 911|$ 1534|
|additional collateral or termination payments for a two-notch downgrade|2989|2500|
    """

    rows = parse_table(table_str)
    one_notch_2013, two_notch_2013 = extract_payments_2013(rows)
    difference = compute_difference(one_notch_2013, two_notch_2013)

    with open(args.output, 'w') as f:
        f.write(str(difference))


if __name__ == '__main__':
    main()
