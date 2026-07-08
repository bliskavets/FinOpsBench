import argparse
import re

def parse_table(table_str):
    """Parses the markdown table and returns a dict mapping description to list of numeric values (2015,2016,2017,2018,2019,thereafter,total)."""
    rows = [r.strip() for r in table_str.strip().split('\n') if r.strip()]
    # remove header rows (first two)
    data_rows = rows[2:]  # skip header and dashed row
    result = {}
    for row in data_rows:
        # Markdown columns separated by '|'
        parts = [p.strip() for p in row.split('|') if p.strip()]
        if not parts:
            continue
        desc = parts[0].lower()
        # clean numeric values, remove $ and commas
        nums = []
        for p in parts[1:]:
            clean = re.sub(r'[^0-9.-]', '', p)  # keep digits and minus/period
            if clean == '':
                nums.append(None)
            else:
                nums.append(float(clean))
        result[desc] = nums
    return result

def compute_percentage(value, total):
    if total == 0:
        return 0.0
    return round((value / total) * 100)

def main(table_str):
    data = parse_table(table_str)
    if 'capital leases' not in data:
        raise ValueError('Capital leases row not found')
    nums = data['capital leases']  # [2015,2016,2017,2018,2019,thereafter,total]
    amount_2016 = nums[1]
    total = nums[-1]
    percentage = compute_percentage(amount_2016, total)
    return f"{percentage}%"

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write answer')
    args = parser.parse_args()

    table_markdown = """
    |description of commitment ( in millions )|description of commitment 2015|description of commitment 2016|description of commitment 2017|description of commitment 2018|description of commitment 2019|description of commitment thereafter|total|
    |-|-|-|-|-|-|-|-|
    |operating leases|$ 427|$ 399|$ 366|$ 311|$ 251|$ 1050|$ 2804|
    |capital leases|36|35|1|1|1|0|74|
    |long-term debt ( 1 )|46|145|79|56|37|1488|1851|
    |endorsement contracts ( 2 )|991|787|672|524|349|1381|4704|
    |product purchase obligations ( 3 )|3688|2014|2014|2014|2014|2014|3688|
    |other ( 4 )|309|108|78|7|3|12|517|
    |total|$ 5497|$ 1474|$ 1196|$ 899|$ 641|$ 3931|$ 13638|
    """

    answer = main(table_markdown)
    with open(args.output, 'w') as f:
        f.write(answer)
