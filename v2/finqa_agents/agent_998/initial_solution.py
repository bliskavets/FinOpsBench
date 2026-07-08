import argparse
import re

def parse_receipts(text):
    """Parse the year -> amount mapping from the table embedded in the multi-line string."""
    table_pattern = r"\|(.*?)\|"  # naïve split by pipe
    lines = [l.strip() for l in text.splitlines() if l.strip().startswith('|')]
    data = {}
    for line in lines:
        # remove leading and trailing pipes then split
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) != 2:
            continue
        year, amount = parts
        # clean the amount string – remove $ , spaces
        amount_clean = re.sub(r'[^0-9]', '', amount)
        if not amount_clean:
            continue
        data[year.lower()] = int(amount_clean)
    return data

SCENARIO_TABLE = """
|2003|$ 459188|
|-|-|
|2004|439959|
|2005|409670|
|2006|363010|
|2007|303085|
|thereafter|1102597|
|total|$ 3077509|
"""

def compute_percentage(data, year):
    year_key = str(year)
    total = data.get('total')
    if total is None:
        raise ValueError('Total row missing from table.')
    value = data.get(year_key)
    if value is None:
        raise ValueError(f'Year {year} missing from table.')
    pct = value / total * 100
    # round to one decimal place as appears in answer
    return f"{pct:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    data = parse_receipts(SCENARIO_TABLE)
    answer = compute_percentage(data, 2004)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
