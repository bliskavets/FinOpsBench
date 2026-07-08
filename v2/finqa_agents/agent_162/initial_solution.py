import argparse
import re
import sys
from io import StringIO


SCENARIO_TABLE = """
|$ in millions|year ended december 2017|year ended december 2016|year ended december 2015|
|-|-|-|-|
|interest rates|$ 40|$ 45|$ 47|
|equity prices|24|25|26|
|currency rates|12|21|30|
|commodity prices|13|17|20|
|diversification effect|-35 ( 35 )|-45 ( 45 )|-47 ( 47 )|
|total|$ 54|$ 63|$ 76|
"""

def parse_table_markdown(table_markdown: str):
    """Parse the markdown table and return a list of rows where each row is a list of cells."""
    rows = []
    for line in StringIO(table_markdown):
        line = line.strip()
        # ignore separator row containing only '-' and '|' characters
        if not line or re.fullmatch(r"[\|\- ]+", line):
            continue
        if line.startswith('|') and line.endswith('|'):
            # split by '|' but drop the first and last empty items after split
            parts = [cell.strip() for cell in line.split('|')[1:-1]]
            rows.append(parts)
    return rows

def extract_value(rows, row_name, column_name):
    """Extract numeric value (in millions) for given row and column names."""
    # locate headers (first row)
    headers = rows[0]
    # mapping header to index
    header_to_idx = {h.lower(): idx for idx, h in enumerate(headers)}
    if column_name.lower() not in header_to_idx:
        raise ValueError(f"Column '{column_name}' not found in table headers: {headers}")
    col_idx = header_to_idx[column_name.lower()]
    target_value = None
    for data_row in rows[1:]:
        if data_row[0].strip().lower() == row_name.lower():
            target_value = data_row[col_idx]
            break
    if target_value is None:
        raise ValueError(f"Row '{row_name}' not found in table")
    # clean the value: remove $ and any non digit / minus / dot
    cleaned = re.sub(r"[^0-9\-\.]+", "", target_value)
    if cleaned == "":
        raise ValueError(f"Unable to parse numeric value from '{target_value}'")
    return float(cleaned)

def determine_answer():
    rows = parse_table_markdown(SCENARIO_TABLE)
    # We are interested in 2016 column
    interest_rate_value = extract_value(rows, "interest rates", "year ended december 2016")
    equity_prices_value = extract_value(rows, "equity prices", "year ended december 2016")
    return "yes" if interest_rate_value > equity_prices_value else "no"

def main():
    parser = argparse.ArgumentParser(description="Compute answer for Goldman Sachs VaR question.")
    parser.add_argument('--output', required=True, help='Path to output file for answer.')
    args = parser.parse_args()

    answer = determine_answer()
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()