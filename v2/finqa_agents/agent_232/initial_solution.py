import argparse
import re

# Raw table data as provided in the scenario description
RAW_TABLE = """
|2015 net revenue|$ 1666|
|nuclear realized price changes|-149 ( 149 )|
|rhode island state energy center|-44 ( 44 )|
|nuclear volume|-36 ( 36 )|
|fitzpatrick reimbursement agreement|41|
|nuclear fuel expenses|68|
|other|-4 ( 4 )|
|2016 net revenue|$ 1542|
"""

def parse_table(raw_table: str):
    """Parses the raw markdown-style table and returns a dict mapping row labels to numeric values."""
    pattern = re.compile(r"\|(.*?)\|(.*?)\|")
    rows = pattern.findall(raw_table)
    result = {}
    for label, value_str in rows:
        label = label.strip()
        # Extract the first number that appears (handles $ and parentheses etc.)
        number_match = re.search(r"-?\d{1,3}(?:,\d{3})*(?:\.\d+)?", value_str.replace("$", ""))
        if number_match:
            num = int(number_match.group(0).replace(",", ""))
            result[label] = num
    return result

def compute_net_change(table_dict):
    """Computes 2016 net revenue minus 2015 net revenue."""
    if '2016 net revenue' not in table_dict or '2015 net revenue' not in table_dict:
        raise ValueError('Required rows not found in the table.')
    return table_dict['2016 net revenue'] - table_dict['2015 net revenue']

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    table_dict = parse_table(RAW_TABLE)
    net_change = compute_net_change(table_dict)

    # Write the answer as a simple string
    with open(args.output, 'w') as f:
        f.write(str(net_change))

if __name__ == '__main__':
    main()