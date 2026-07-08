import argparse
import re

TABLE_TEXT = """
|in millions|year ended december 2012|year ended december 2011|year ended december 2010|
|-|-|-|-|
|icbc|$ 408|$ -517 ( 517 )|$ 747|
|equity securities ( excluding icbc )|2392|1120|2692|
|debt securities and loans|1850|96|2597|
|other|1241|1443|1505|
|total net revenues|5891|2142|7541|
|operating expenses|2666|2673|3361|
|pre-tax earnings/ ( loss )|$ 3225|$ -531 ( 531 )|$ 4180|
"""

def _clean_numeric(cell: str) -> float:
    """Convert a table cell containing a numeric representation into a float.
    Handles $, commas, parentheses for negatives, etc.
    """
    cell = cell.strip()
    if not cell:
        return 0.0
    # Detect negative values represented as "-number" or "( number )"
    negative = False
    # Parentheses indicate negative in the given text, but the table already contains "-" as well.
    if '(' in cell and ')' in cell:
        negative = True
    # Remove dollar signs, commas, parentheses and spaces
    cleaned = re.sub(r'[\$,]', '', cell)  # remove $ and commas
    cleaned = cleaned.replace('(', '').replace(')', '').strip()
    # There might still be a leading minus sign
    if cleaned.startswith('-'):
        negative = True
        cleaned = cleaned.lstrip('-').strip()
    # Some cells might contain explanations after a space, keep only the first token that looks numeric
    cleaned = cleaned.split()[0]
    try:
        value = float(cleaned)
    except ValueError:
        # If parsing fails, return 0 to avoid crashing; but this shouldn't happen for our data
        return 0.0
    return -value if negative else value


def parse_table(table_text: str):
    """Parse the markdown table into a list of rows with their values as floats."""
    lines = [line.strip() for line in table_text.strip().split('\n') if line.strip()]
    # Skip header and separator lines (first two lines)
    data_lines = lines[2:]
    table = []
    for line in data_lines:
        # Ensure the line is a data row starting and ending with '|'
        if not (line.startswith('|') and line.endswith('|')):
            continue
        cells = [c.strip() for c in line.split('|')[1:-1]]  # remove leading/trailing empty split
        table.append(cells)
    return table


def extract_required_values(table):
    equity_2011 = None
    total_net_rev_2011 = None
    for row in table:
        row_name = row[0].lower()
        if 'equity securities' in row_name:
            equity_2011 = _clean_numeric(row[2])  # column index 2 -> 2011
        elif 'total net revenues' in row_name:
            total_net_rev_2011 = _clean_numeric(row[2])
    if equity_2011 is None or total_net_rev_2011 is None:
        raise ValueError("Required rows not found in table.")
    return equity_2011, total_net_rev_2011


def compute_percentage(part: float, whole: float) -> str:
    if whole == 0:
        raise ZeroDivisionError("Whole value is zero, cannot compute percentage.")
    percentage = (part / whole) * 100
    # Round to nearest whole number and format with % sign
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the file to write the answer')
    args = parser.parse_args()

    # Parse the markdown table
    parsed_table = parse_table(TABLE_TEXT)
    # Extract 2011 values for equity securities (excluding ICBC) and total net revenues
    equity_2011, total_net_rev_2011 = extract_required_values(parsed_table)
    # Compute the desired percentage
    answer = compute_percentage(equity_2011, total_net_rev_2011)

    # Write the answer to the specified output file
    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
