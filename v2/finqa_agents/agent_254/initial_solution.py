import argparse, re, sys

def parse_markdown_table(table_str):
    """Parses a very small markdown table into a list of rows (list of strings)."""
    rows = []
    for line in table_str.strip().splitlines():
        line = line.strip()
        # Consider only lines that look like a markdown table row (start and end with |)
        if line.startswith('|') and line.endswith('|'):
            # split but keep empty cell at beginning due to leading pipe
            cells = [c.strip() for c in line.split('|')[1:-1]]
            rows.append(cells)
    return rows


def extract_cash_values(table_str):
    """Return dict year -> numeric cash value (int)."""
    rows = parse_markdown_table(table_str)
    if not rows:
        raise ValueError("No rows parsed from markdown table.")

    header = rows[0]  # ['','2008','2007','2006']  first cell may be empty
    # Map header year strings to column index
    year_to_col = {}
    for idx, cell in enumerate(header):
        # header might contain empty cell first; years are 4-digit numbers
        if re.fullmatch(r'\d{4}', cell):
            year_to_col[int(cell)] = idx

    # Find the cash row
    cash_row = None
    for r in rows[2:]:  # skip header and separator row
        if r and r[0].lower().startswith('cash cash equivalents'):
            cash_row = r
            break
    if cash_row is None:
        raise ValueError("Cash equivalents row not found.")

    cash_values = {}
    for year, col in year_to_col.items():
        if col >= len(cash_row):
            continue
        cell = cash_row[col]
        # remove $ , and spaces
        num_str = re.sub(r'[^0-9.]', '', cell)
        if num_str == '':
            continue
        cash_values[year] = int(float(num_str))
    return cash_values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    # The markdown table extracted from the scenario description.
    markdown_table = """
||2008|2007|2006|
|-|-|-|-|
|cash cash equivalents and short-term investments|$ 24490|$ 15386|$ 10110|
|accounts receivable net|$ 2422|$ 1637|$ 1252|
|inventory|$ 509|$ 346|$ 270|
|working capital|$ 20598|$ 12676|$ 8066|
|annual operating cash flow|$ 9596|$ 5470|$ 2220|
"""

    cash_dict = extract_cash_values(markdown_table)
    # We need increase from 2007 to 2008 in millions
    increase = cash_dict[2008] - cash_dict[2007]

    answer = str(increase)  # already millions according to table

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
