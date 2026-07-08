import argparse
import re
import sys

def extract_int(value_str: str) -> int:
    """Convert a string like "$ 18.84" or "2972951" to int (ignore $ and decimals)."""
    # remove currency symbols, commas, whitespace
    cleaned = value_str.replace("$", "").replace(",", "").strip()
    # if it contains a decimal point, take part before decimal
    if "." in cleaned:
        cleaned = cleaned.split(".")[0]
    # ensure digits
    digits = re.findall(r"\d+", cleaned)
    if not digits:
        raise ValueError(f"No digits found in '{value_str}'")
    return int(digits[0])

# The table as presented in the scenario description (kept here for reproducibility)
TABLE = """
|period|( a ) total number of shares purchased ( 1 ) ( 2 )|( b ) average price paid per share ( 1 ) ( 3 )|( c ) total number of shares purchased as part of publicly announced plans or programs ( 2 )|( d ) maximum number ( or approximate dollar value ) of shares that may yet be purchased under the plans or programs ( 2 )|
|-|-|-|-|-|
|9/30/07 to 10/26/07|2972951|$ 18.84|2964225|$ 4267375081|
|10/27/07 to 11/23/07|5709917|$ 17.23|5706600|$ 4169061854|
|11/24/07 to 12/31/07|25064045|$ 16.04|25064045|$ 3767061887|
|total|33746913|$ 16.49|33734870||
"""

def parse_table(table_str: str):
    """Parse the markdown table into a list of dicts keyed by column header."""
    lines = [line.strip() for line in table_str.strip().splitlines() if line.strip()]
    header_line = lines[0]
    headers = [h.strip().strip('|').strip() for h in header_line.split('|') if h]
    data_rows = []
    for line in lines[2:]:  # skip header and separator lines
        if line.startswith('|'):
            parts = [p.strip() for p in line.split('|')[1:-1]]  # ignore leading and trailing '' from split
            row_dict = dict(zip(headers, parts))
            data_rows.append(row_dict)
    return data_rows

def compute_percentage_after_date(rows, cutoff_row_label="11/24/07 to 12/31/07", total_label="total"):
    after_shares = None
    total_shares = None
    for row in rows:
        period = row['period']
        if period == cutoff_row_label:
            after_shares = extract_int(row['( a ) total number of shares purchased ( 1 ) ( 2 )'])
        if period == total_label:
            total_shares = extract_int(row['( a ) total number of shares purchased ( 1 ) ( 2 )'])
    if after_shares is None or total_shares is None:
        raise ValueError("Required rows not found in the table")
    percentage = round(after_shares / total_shares * 100, 1)
    return f"{percentage}%"

def main():
    parser = argparse.ArgumentParser(description="Compute percent of shares purchased after 11/24/07.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    rows = parse_table(TABLE)
    answer = compute_percentage_after_date(rows)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
