import argparse, re, textwrap

def extract_proved_carrying_amount(text: str) -> float:
    """Return carrying amount of proved oil and gas properties for 2017 in million USD"""
    # Regex to capture the number before "million" in the 2017 sentence
    m = re.search(r"During 2017[^$]*\$\s*([\d,]+)\s*million", text, re.IGNORECASE)
    if not m:
        raise ValueError("Could not find proved carrying amount for 2017")
    # remove commas, convert to float
    return float(m.group(1).replace(',', ''))


def parse_markdown_table(table_str: str):
    """Parse a md table into list of rows (list of cells)."""
    rows = []
    for line in table_str.splitlines():
        line = line.strip()
        # skip separators and empty lines
        if not line or line.startswith('||') or line.startswith('|-'):
            continue
        if line.startswith('|'):
            # remove leading and trailing bar, then split
            cells = [c.strip() for c in line.strip('|').split('|')]
            rows.append(cells)
    return rows


def extract_total_carrying_begin_2017(table_str: str) -> float:
    """Return the total carrying amount at beginning of 2017 in million USD"""
    rows = parse_markdown_table(table_str)
    # Find header to know index of 2017 column
    header = None
    for r in rows:
        if r[0].lower().startswith('2018') or r[0] == 'carrying amount at beginning of period':
            # probably header row exists earlier, but safer get by len check
            pass
    # Actually first meaningful data row has header cells already aligned:
    # [ 'carrying amount at beginning of period', '$ 946848', '$ 912926']
    for r in rows:
        if r[0].lower().startswith('carrying amount at beginning of period'):
            value_2017 = r[2]  # third cell
            # remove $ and commas and spaces
            value_2017_clean = re.sub(r'[^0-9.]', '', value_2017)
            return float(value_2017_clean) / 1000.0  # convert to million
    raise ValueError("Could not find carrying amount at beginning of 2017")


def compute_percentage(proved_million: float, total_million: float) -> str:
    pct = proved_million / total_million * 100
    return f"{pct:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    scenario_text = textwrap.dedent("""
    During 2017 , proved oil and gas properties with a carrying amount of $ 370 million were written down to their fair value of $ 146 million , resulting in pretax impairment charges of $ 224 million .
    """)

    table_markdown = textwrap.dedent("""
    ||2018|2017|
    |-|-|-|
    |carrying amount at beginning of period|$ 946848|$ 912926|
    |liabilities incurred|79057|54764|
    |liabilities settled ( 1 )|-70829 ( 70829 )|-61871 ( 61871 )|
    |accretion|36622|34708|
    |revisions|-38932 ( 38932 )|-9818 ( 9818 )|
    |foreign currency translations|1611|16139|
    |carrying amount at end of period|$ 954377|$ 946848|
    |current portion|$ 26214|$ 19259|
    |noncurrent portion|$ 928163|$ 927589|
    """)

    proved_carry_million = extract_proved_carrying_amount(scenario_text)
    total_carry_million = extract_total_carrying_begin_2017(table_markdown)
    answer = compute_percentage(proved_carry_million, total_carry_million)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()