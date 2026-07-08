import argparse
import re

SCENARIO_TABLE = """
|$ in billions|average for theyear ended december 2016|average for theyear ended december 2015|average for theyear ended december 2014|
|-|-|-|-|
|alternative investments|$ 149|$ 145|$ 145|
|equity|256|247|225|
|fixed income|578|530|499|
|total long-term assets under supervision|983|922|869|
|liquidity products|326|272|248|
|total assets under supervision|$ 1309|$ 1194|$ 1117|
"""

def parse_table(table_markdown):
    """Parses the tiny markdown table above and returns a dict
    mapping asset class -> dict(year->value) where value is float (billions)
    """
    lines = [l.strip() for l in table_markdown.strip().splitlines() if l.strip()]    
    # skip header (first two rows)
    data_lines = lines[2:]  # header + separator consumed
    result = {}
    for line in data_lines:
        # remove starting and trailing |, then split
        cells = [c.strip() for c in line.strip('|').split('|')]
        asset_class = cells[0].lower()
        # extract 2016 column which is index 1
        val_2016_raw = cells[1]
        # remove $ sign and commas
        val_2016 = float(re.sub(r'[^0-9.]', '', val_2016_raw))
        result[asset_class] = val_2016
    return result

def compute_percentage(table_dict):
    fixed_income = table_dict.get('fixed income')
    total_long_term = table_dict.get('total long-term assets under supervision')
    if fixed_income is None or total_long_term is None:
        raise ValueError("Necessary data missing from table")
    percentage = (fixed_income / total_long_term) * 100
    # round to nearest whole number as per the reported answer
    return f"{round(percentage)}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    table_dict = parse_table(SCENARIO_TABLE)
    answer = compute_percentage(table_dict)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()