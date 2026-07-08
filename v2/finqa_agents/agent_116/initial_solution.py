import argparse, re, json, sys

def parse_table(table_str):
    """Parses the markdown-like table and returns dict[row_name] -> list(values as float)"""
    lines = [ln.strip() for ln in table_str.splitlines() if ln.strip()]
    # filter header separators lines starting with '|-'
    data_rows = [ln for ln in lines if ln.startswith('|') and not ln.startswith('|-') and not ln.startswith('||')]

    result = {}
    for row in data_rows:
        # remove leading and trailing '|'
        row = row.strip('|')
        parts = [p.strip() for p in row.split('|')]
        name = parts[0].lower()
        # numeric cells follow like "$ 140" etc.
        values = []
        for cell in parts[1:]:
            match = re.search(r"([0-9]+(?:\.[0-9]+)?)", cell.replace(',', ''))
            if match:
                values.append(float(match.group(1)))
        result[name] = values
    return result


def compute_lowest_first_year_return(table_dict):
    lowest_return = None
    for name, values in table_dict.items():
        if len(values) < 2:
            continue
        initial, first_year = values[0], values[1]
        if initial == 0:
            continue
        ret = (first_year / initial) - 1
        if lowest_return is None or ret < lowest_return:
            lowest_return = ret
    # convert to percent string
    percent = round(lowest_return * 100)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Raw scenario containing the table (manually included for parsing)
    table_markdown = """
||12/31/2013|12/31/2014|12/31/2015|12/31/2016|12/31/2017|12/31/2018|
|-|-|-|-|-|-|-|
|hum|$ 100|$ 140|$ 176|$ 202|$ 247|$ 287|
|s&p 500|$ 100|$ 114|$ 115|$ 129|$ 157|$ 150|
|peer group|$ 100|$ 128|$ 135|$ 137|$ 173|$ 191|
"""

    table = parse_table(table_markdown)
    answer = compute_lowest_first_year_return(table)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()