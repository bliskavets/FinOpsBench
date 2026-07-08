import argparse, re, sys, json, math

def extract_table_data(text):
    """Parses a markdown style table and returns a dict year->value (int)."""
    # Find the table block: lines that start and end with '|'
    in_table = False
    data = {}
    for line in text.splitlines():
        if line.strip().startswith('|') and line.strip().endswith('|'):
            # Skip separator row starting with |-
            if set(line.strip()) <= {'|', '-', ' '}:
                in_table = True
                continue
            # Real row
            parts = [p.strip() for p in line.strip().strip('|').split('|')]
            if len(parts) < 2:
                continue
            year, total_str = parts[0], parts[1]
            # Clean numeric value, remove $, commas, spaces
            num_match = re.findall(r'[\d,]+', total_str)
            if not num_match:
                continue
            num_str = num_match[0].replace(',', '')
            try:
                value = int(num_str)
            except ValueError:
                continue
            data[year.lower()] = value
    return data

def compute_percentage(data):
    numerator = data.get('thereafter')
    denominator = data.get('total')
    if numerator is None or denominator is None or denominator == 0:
        raise ValueError('Required data not found')
    percentage = numerator / denominator * 100
    # round to nearest whole number as the original answer format is an integer percentage
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    scenario_text = """
    maturities of debt the scheduled maturities of the outstanding debt balances , excluding debt fair value adjustments as of december 31 , 2014 , are summarized as follows ( in millions ) : .

    ----
    Table:

    |year|total|
    |-|-|
    |2015|$ 2717|
    |2016|1684|
    |2017|3059|
    |2018|2328|
    |2019|2819|
    |thereafter|28422|
    |total|$ 41029|
    ----
    """
    data = extract_table_data(scenario_text)
    answer = compute_percentage(data)

    # write answer to file
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()