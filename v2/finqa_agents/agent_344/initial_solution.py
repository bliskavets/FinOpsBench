import argparse
import re

table_str = """
|year|vesting of restricted shares|
|2017|1476832|
|2018|2352443|
|2019|4358728|
|2020|539790|
|2021|199850|
|thereafter|110494|
|total outstanding|9038137|
"""

def parse_table(table_text):
    """Parse the markdown style table and return a dict mapping year/category to shares.
    """
    rows = [row.strip() for row in table_text.strip().splitlines() if row.strip()]
    data = {}
    # Skip the header row (first) and separator row (second) if present
    for row in rows[1:]:
        # expect something like |2017|1476832|
        cols = [c for c in row.split('|') if c]
        if len(cols) >= 2:
            key = cols[0].strip()
            # remove commas if any and cast to int
            value_str = re.sub(r'[^0-9]', '', cols[1])
            if value_str:
                data[key] = int(value_str)
    return data

def compute_percentage_after_2021(data):
    """Compute percentage of shares set to vest after 2021.
    """
    # Shares that vest after 2021 are captured in the 'thereafter' bucket
    shares_after_2021 = data.get('thereafter', 0)
    total_outstanding = data.get('total outstanding') or data.get('total outstanding'.title()) or 0
    if total_outstanding == 0:
        raise ValueError("Total outstanding shares not found in the table.")
    percentage = shares_after_2021 / total_outstanding * 100
    # Round to nearest whole number as in typical financial reporting
    percentage_rounded = round(percentage)
    return f"{percentage_rounded}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    data = parse_table(table_str)
    answer = compute_percentage_after_2021(data)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()