import argparse, re, json, sys, math, textwrap

def parse_number(text):
    """Extract first occurrence of a signed float in the string."""
    # Remove commas in thousands separators
    text = text.replace(',', '')
    match = re.search(r'-?\d+(?:\.\d+)?', text)
    if not match:
        raise ValueError(f"No numeric value found in '{text}'")
    return float(match.group())


def get_unrealized_gain_long_term_debt():
    """Compute unrealized gain on hedges of long-term debt for 2006 from the table."""
    # The table copied from the scenario description (dashes trimmed for readability)
    table = textwrap.dedent("""
    |($ in millions)|2006 carryingamount|2006 fairvalue|2005 carryingamount|2005 fairvalue|
    |long-term debt including current portion|$ 2311.6|$ 2314.1|$ 1482.9|$ 1496.6|
    |unrealized gain ( loss ) on derivative contracts|2013|3.7|2013|-0.1 ( 0.1 )|
    """)

    rows = []
    for line in table.strip().split("\n"):
        if not line.startswith('|'):
            continue  # Skip header or empty lines
        parts = [p.strip() for p in line.strip().strip('|').split('|')]
        rows.append(parts)

    # First row is header
    header = rows[0]
    rows_data = rows[1:]

    # Identify indices of the columns we need
    try:
        idx_carry = header.index('2006 carryingamount')
        idx_fair = header.index('2006 fairvalue')
    except ValueError:
        raise RuntimeError('Expected headers not found in the table.')

    for row in rows_data:
        descriptor = row[0].lower()
        if 'long-term debt' in descriptor:
            carrying = parse_number(row[idx_carry])
            fair = parse_number(row[idx_fair])
            gain = round(fair - carrying, 1)  # keep one decimal place as in the sample answer
            # Remove negative zero possibility
            if gain == -0.0:
                gain = 0.0
            return str(gain)

    raise RuntimeError('Long-term debt row not found.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write answer')
    args = parser.parse_args()

    answer = get_unrealized_gain_long_term_debt()

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()