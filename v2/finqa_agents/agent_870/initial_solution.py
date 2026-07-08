import argparse
import re

SCENARIO = """
in january 2016 , the company issued $ 800 million of debt securities consisting of a $ 400 million aggregate principal three year fixed rate note with a coupon rate of 2.00% ( 2.00 % ) and a $ 400 million aggregate principal seven year fixed rate note with a coupon rate of 3.25% ( 3.25 % ) .
...
----
Table:

|2018|$ 550|
|-|-|
|2019|397|
|2020|300|
|2021|1017|
|2022|497|
----
."""


def extract_table(section: str):
    """Extracts the year and amount pairs that are located inside markdown table syntax.
    Returns dict[int, float]
    """
    # Find the part between the first and second '----' lines
    parts = section.split('----')
    if len(parts) < 3:
        return {}
    table_text = parts[2]  # between the markers (index 2 because split gives '', before, between, after?)
    # Actually after split pattern, index positions: 0(before first delim),1(text between first and second delim),2(after second delim)
    # Let's identify by search for "Table:" then following lines until next '----'
    table_match = re.search(r'Table:\n(.*?)----', section, re.S)
    if table_match:
        table_text = table_match.group(1)
    # Each line with format |year|amount|
    data = {}
    for line in table_text.strip().splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue
        # Skip separator line like |-| -|
        if re.match(r"\|\s*-+\s*\|", line):
            continue
        # Remove leading and trailing '|'
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 2:
            continue
        year_str, amount_str = parts[0], parts[1]
        # Clean
        year = int(re.sub(r'[^0-9]', '', year_str))
        amount = float(re.sub(r'[^0-9.]', '', amount_str))
        data[year] = amount
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_dict = extract_table(SCENARIO)
    # Extract 2021 and 2022 amounts
    amount_2021 = table_dict.get(2021)
    amount_2022 = table_dict.get(2022)

    if amount_2021 is None or amount_2022 is None:
        raise ValueError('Required years not found in the table')

    answer = 'yes' if amount_2021 > amount_2022 else 'no'

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
