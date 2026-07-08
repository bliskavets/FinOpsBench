import argparse
import re

def parse_value(value_str):
    """Parse a value like "$ 530" or "530" to float (billions)."""
    # remove $ sign, commas, extra spaces
    cleaned = value_str.replace('$', '').replace(',', '').strip()
    try:
        return float(cleaned)
    except ValueError:
        # If value contains non-numeric characters, strip them out
        num = re.findall(r"[-+]?[0-9]*\.?[0-9]+", cleaned)
        if num:
            return float(num[0])
        raise

TABLE = """
|$ in billions|average for theyear ended december 2016|average for theyear ended december 2015|average for theyear ended december 2014|
|-|-|-|-|
|alternative investments|$ 149|$ 145|$ 145|
|equity|256|247|225|
|fixed income|578|530|499|
|total long-term assets under supervision|983|922|869|
|liquidity products|326|272|248|
|total assets under supervision|$ 1309|$ 1194|$ 1117|
"""

def extract_column_indices(header_row):
    parts = [p.strip() for p in header_row.split('|') if p]
    # map header titles to index
    mapping = {title: idx for idx, title in enumerate(parts)}
    return mapping


def get_table_data(table_str):
    lines = [line for line in table_str.strip().split('\n') if line.strip()]
    header = lines[0]
    lines = lines[2:]  # skip header and separator
    data = {}
    for line in lines:
        parts = [p.strip() for p in line.split('|') if p]
        if len(parts) < 4:
            continue
        row_name = parts[0].lower()
        # build data dict mapping row_name -> list of column values [2016, 2015, 2014]
        data[row_name] = [parse_value(v) for v in parts[1:4]]
    return data


def compute_percentage(fixed_income_2015, total_long_term_2015):
    if total_long_term_2015 == 0:
        return None
    return round((fixed_income_2015 / total_long_term_2015) * 100)


def main(output_path):
    data = get_table_data(TABLE)
    fixed_income_2015 = data['fixed income'][1]  # index 1 corresponds to 2015
    total_long_term_2015 = data['total long-term assets under supervision'][1]
    percentage = compute_percentage(fixed_income_2015, total_long_term_2015)
    answer = f"{percentage}%"
    with open(output_path, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage of fixed income in total long-term AUS for 2015")
    parser.add_argument('--output', required=True, help='Output file path for the answer')
    args = parser.parse_args()
    main(args.output)