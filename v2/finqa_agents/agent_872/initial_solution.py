import argparse
import re

TABLE_STR = """
||amount ( in millions )|
|-|-|
|2015 net revenue|$ 1666|
|nuclear realized price changes|-149 ( 149 )|
|rhode island state energy center|-44 ( 44 )|
|nuclear volume|-36 ( 36 )|
|fitzpatrick reimbursement agreement|41|
|nuclear fuel expenses|68|
|other|-4 ( 4 )|
|2016 net revenue|$ 1542|
"""

def clean_number(raw: str) -> int:
    """Extract *the first* signed integer appearing in *raw* and return it.

    Examples
    --------
    "$ 1666"              -> 1666
    "-149 ( 149 )"        -> -149
    "41"                  -> 41
    """
    # Look for an optional sign followed by digits and optional commas
    match = re.search(r"[-]?\d[\d,]*", raw.replace("$", ""))
    if not match:
        raise ValueError(f"Could not find numeric value in '{raw}'")
    # Remove any embedded commas, then convert to int
    number_str = match.group().replace(",", "")
    return int(number_str)

def parse_table(table_str: str):
    """Parse the pipe table and return a dict mapping description -> number."""
    rows = {}
    for line in table_str.strip().split("\n"):
        line = line.strip()
        if not line or line.startswith("||") or line.startswith("|-"):
            continue  # skip header/separator lines
        # Data rows look like |desc|value|
        parts = [p.strip() for p in line.split('|') if p.strip()]
        if len(parts) != 2:
            continue  # malformed row, skip
        desc, val_raw = parts
        rows[desc.lower()] = clean_number(val_raw)
    return rows

def compute_adjusted_2016_net_revenue(rows):
    reported_2016 = rows.get('2016 net revenue')
    gain_fitz = rows.get('fitzpatrick reimbursement agreement')
    if reported_2016 is None or gain_fitz is None:
        raise ValueError("Required rows not found in the table")
    return reported_2016 - gain_fitz

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer')
    args = parser.parse_args()

    rows = parse_table(TABLE_STR)
    adjusted_net_rev = compute_adjusted_2016_net_revenue(rows)

    with open(args.output, 'w') as f:
        f.write(str(adjusted_net_rev))

if __name__ == '__main__':
    main()