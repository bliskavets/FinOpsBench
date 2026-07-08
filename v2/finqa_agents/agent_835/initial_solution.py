import argparse
import re

SCENARIO = """
( 3 ) refer to note 2 201csummary of significant accounting principles and practices 201d for further information .
13 .
employee benefitsp y defined contribution savings plans aon maintains defined contribution savings plans for the benefit of its employees .
... (text truncated for brevity in parsing step) ...
----
Table:

|years ended december 31|2018|2017|2016|
|-|-|-|-|
|u.s .|$ 98|$ 105|$ 121|
|u.k .|45|43|43|
|netherlands and canada|25|25|27|
|total|$ 168|$ 173|$ 191|
----
"""

def extract_table_block(text: str) -> str:
    """Extract the markdown table between the Table markers."""
    # Find the block between the first appearance of '|years ended' and the ending '----' line after it
    start_idx = text.find('|years ended')
    if start_idx == -1:
        raise ValueError("Table start not found")
    # slice from start to end delimiter
    end_idx = text.find('----', start_idx)
    if end_idx == -1:
        end_idx = len(text)
    return text[start_idx:end_idx]

def parse_markdown_table(md_table: str):
    """Parse markdown table into list of rows, each row is list of cell strings."""
    lines = [ln.strip() for ln in md_table.strip().split('\n') if ln.strip()]
    # skip the alignment separator line which usually contains -|-|
    header = lines[0]
    data_lines = [ln for ln in lines[2:]]  # skip header and alignment line
    rows = []
    for ln in data_lines:
        # remove leading and trailing '|'
        if ln.startswith('|') and ln.endswith('|'):
            ln = ln[1:-1]
        cells = [c.strip() for c in ln.split('|')]
        rows.append(cells)
    return rows

def get_uk_expenses(rows):
    """Return list of three floats corresponding to 2018,2017,2016 UK expenses."""
    for row in rows:
        name = row[0].lower().replace(' ', '').replace('.', '')
        if name == 'uk':
            # cells order: name, 2018, 2017, 2016
            values = []
            for cell in row[1:4]:
                # remove dollar sign and commas
                num = re.sub(r'[^0-9.]', '', cell)
                values.append(float(num))
            return values
    raise ValueError("UK row not found")

def compute_average(nums):
    return sum(nums) / len(nums)

def main(output_path: str):
    table_block = extract_table_block(SCENARIO)
    rows = parse_markdown_table(table_block)
    uk_values = get_uk_expenses(rows)
    avg = compute_average(uk_values)
    # Round to 2 decimals as typical financial reporting
    answer = round(avg, 2)
    with open(output_path, 'w') as f:
        f.write(str(answer))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()
    main(args.output)