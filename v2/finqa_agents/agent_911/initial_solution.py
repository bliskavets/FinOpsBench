import argparse, re, json, sys

def extract_balance_values(table_markdown):
    """Extract the numeric balance at end of fiscal year for 2016 and 2018 from the markdown table string."""
    # Find the line that starts with the row header for balance at end of fiscal year
    balance_line = None
    for line in table_markdown.splitlines():
        if line.lower().startswith('|balance at end of fiscal year'):  # markdown row starts with |
            balance_line = line
            break
    if balance_line is None:
        raise ValueError("Could not find balance line in table.")

    # The row will look like:
    # |balance at end of fiscal year|$ 229.4|$ 219.1|$ 177.2|
    # Split by '|' and strip
    parts = [p.strip() for p in balance_line.strip().split('|') if p.strip()]
    # parts[0] will be the row header, then 2018, 2017, 2016 respectively
    if len(parts) < 4:
        raise ValueError("Unexpected number of columns in balance row: " + str(parts))
    # Remove any currency symbols and commas, convert to float
    def to_float(s):
        return float(re.sub(r'[^0-9.\-]', '', s))

    balance_2018 = to_float(parts[1])
    balance_2017 = to_float(parts[2])  # not used
    balance_2016 = to_float(parts[3])
    return balance_2016, balance_2018


def compute_percent_increase(old, new):
    return round((new - old) / old * 100, 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # The table extracted from the scenario (embedded here for deterministic processing)
    table_markdown = """
| |2018|2017|2016|
|-|-|-|-|
|balance at beginning of fiscal year|$ 219.1|$ 177.2|$ 100.2|
|increases|50.8|54.3|24.8|
|allowances related to purchase accounting ( 1 )|0.1|12.4|63.0|
|reductions|-40.6 ( 40.6 )|-24.8 ( 24.8 )|-10.8 ( 10.8 )|
|balance at end of fiscal year|$ 229.4|$ 219.1|$ 177.2|
"""

    balance_2016, balance_2018 = extract_balance_values(table_markdown)
    percent_increase = compute_percent_increase(balance_2016, balance_2018)

    answer = f"{percent_increase}%"

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()