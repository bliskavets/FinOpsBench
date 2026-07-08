import argparse, re, json, sys, os, textwrap

def extract_numbers_from_table(table_text, row_name):
    """Locate the row that starts with row_name (case-insensitive, strips spaces)
    and return the pair of (value_2013, value_2012) as floats (in millions)."""
    pattern = re.compile(r"^\s*\|?\s*" + re.escape(row_name) + r"\s*\|([^\n]+)", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(table_text)
    if not match:
        raise ValueError(f"Row '{row_name}' not found in table text")

    # The row after the title contains two numeric columns separated by '|'
    row_rest = match.group(1)  # everything after first pipe until newline
    # Split by '|' to get the two columns (2013 and 2012)
    cols = [c.strip() for c in row_rest.split('|') if c.strip()]
    if len(cols) < 2:
        raise ValueError(f"Could not parse two numeric columns for {row_name}: {cols}")

    def clean_number(s):
        s = s.replace('$', '').replace(',', '').strip()
        return float(s)

    value_2013 = clean_number(cols[0])
    value_2012 = clean_number(cols[1])
    return value_2013, value_2012


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # Raw table extracted from the scenario description
    table_text = textwrap.dedent("""
    |in millions|dec . 312013|dec . 312012|
    |-|-|-|
    |total consumer lending|$ 2161|$ 2318|
    |total commercial lending|578|541|
    |total tdrs|$ 2739|$ 2859|
    |nonperforming|$ 1511|$ 1589|
    |accruing ( a )|1062|1037|
    |credit card|166|233|
    |total tdrs|$ 2739|$ 2859|
    """)

    # Extract numbers for nonperforming loans
    val_2013, val_2012 = extract_numbers_from_table(table_text, 'nonperforming')

    # Change from 2012 to 2013 (absolute value in millions as per report)
    change = abs(val_2013 - val_2012)

    # Format as integer without decimals since the values are given in millions
    answer = str(int(change))

    # Write answer to file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()