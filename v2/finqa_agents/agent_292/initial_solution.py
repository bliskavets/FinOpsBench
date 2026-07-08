import argparse, re, sys, textwrap

def extract_commitments(text: str):
    """Parse the markdown-like table inside *text* and return a dict mapping
    rows (e.g. '2016', 'total') to float values found."""
    rows = {}

    # Locate table lines – they start with a pipe and contain another pipe
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('|') and line.count('|') >= 2:
            # Remove leading / trailing pipe if present then split
            parts = [p.strip() for p in line.strip('|').split('|')]
            if len(parts) < 2:
                continue
            key, value = parts[0], parts[1]
            # ignore header separator row like "- -"
            if set(key) == {'-'}:
                continue
            # Normalise value: drop $ and commas and trailing text
            value_clean = re.sub(r'[^0-9\.]+', '', value)
            if value_clean == '':
                continue
            try:
                rows[key.lower()] = float(value_clean)
            except ValueError:
                pass
    return rows


def compute_percentage(rows, year='2016', total_key='total'):
    try:
        year_value = rows[year]
        total = rows[total_key]
    except KeyError:
        raise ValueError('Required keys not found in table')

    percentage = round(year_value / total * 100)
    return f"{int(percentage)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of purchase commitments due in 2016")
    parser.add_argument('--output', required=True, help='File to write answer to')
    args = parser.parse_args()

    # The scenario text including the table (shortened context for clarity)
    scenario_text = textwrap.dedent("""
    interest expense related to capital lease obligations was $ 1.6 million during the year ended december 31 , 2015 , and $ 1.6 million during both the years ended december 31 , 2014 and 2013 .
    purchase commitments in the table below , we set forth our enforceable and legally binding purchase obligations as of december 31 , 2015 .
    total purchase commitments were as follows ( dollars in millions ) : .

    ----
    Table:

    |2016|$ 95.3|
    |-|-|
    |2017|60.3|
    |2018|28.0|
    |2019|28.0|
    |2020|23.4|
    |thereafter|77.0|
    |total|$ 312.0|
    ----
    """)

    rows = extract_commitments(scenario_text)
    answer = compute_percentage(rows)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
