import argparse, re, textwrap

def extract_table_data(table_str):
    lines = [line.strip() for line in table_str.strip().splitlines() if line.strip()]
    # remove header (first two lines)
    data_lines = [l for l in lines if l.startswith('|')][2:]
    records = {}
    for line in data_lines:
        # remove leading and trailing '|', then split
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) != 2:
            continue
        assumption, impact_str = parts
        # find number in impact_str
        m = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)", impact_str)
        if not m:
            continue
        amount = float(m.group(1))
        records[assumption.lower()] = amount
    return records


def solve():
    # --- Scenario table taken from the description ---
    table_markdown = textwrap.dedent("""
    |change in assumption|estimatedincrease to 2008pensionexpense ( in millions )|
    |-|-|
    |.5% ( .5 % ) decrease in discount rate|$ 1|
    |.5% ( .5 % ) decrease in expected long-term return on assets|$ 10|
    |.5% ( .5 % ) increase in compensation rate|$ 2|
    """)

    records = extract_table_data(table_markdown)

    # identify the two assumptions we care about
    disc_key = None
    return_key = None
    for key in records:
        if 'decrease in discount rate' in key:
            disc_key = key
        if 'decrease in expected long-term return' in key:
            return_key = key
    if disc_key is None or return_key is None:
        raise ValueError("Necessary assumptions not found in table.")

    impact_discount = records[disc_key]
    impact_return = records[return_key]

    answer = 'yes' if impact_discount > impact_return else 'no'
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    answer = solve()

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()