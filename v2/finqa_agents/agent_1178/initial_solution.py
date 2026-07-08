import argparse
import re

# Scenario's relevant table as multiline string (extracted from the disclosure above)
TABLE_STR = """
|( in millions )|2003|pro forma2002 ( a )|
|-|-|-|
|asset retirement obligations as of january 1|$ 339|$ 316|
|liabilities incurred during 2003 ( b )|32|2013|
|liabilities settled during 2003 ( c )|-42 ( 42 )|2013|
|accretion expense ( included in depreciation depletion and amortization )|20|23|
|revisions of previous estimates|41|2013|
|asset retirement obligations as of december 31|$ 390|$ 339|
"""

def clean_numeric(s: str) -> int:
    """Extract a clean integer from a cell that may contain $ signs, commas, spaces, and annotations."""
    # keep digits and minus sign only
    cleaned = re.sub(r"[^0-9\-]", "", s)
    # If the cell had parenthetical negatives, handle them (e.g., "(42)")
    if s.strip().startswith('(') and cleaned:
        cleaned = '-' + cleaned
    return int(cleaned)

def compute_total_asset_retirement_obligations(table_str: str) -> int:
    """Parse the markdown table to obtain the 2003 and 2002 year-end asset retirement obligation values
    and return their sum."""
    for line in table_str.splitlines():
        line = line.strip()
        if not line.startswith('|'):
            continue  # skip non-table lines
        # The desired row starts with |asset retirement obligations as of december 31|
        if line.lower().startswith('|asset retirement obligations as of december 31'):
            # split into cells, discard the leading and trailing '|'
            cells = [c.strip() for c in line.strip('|').split('|')]
            if len(cells) < 3:
                raise ValueError("Unexpected table format in target row")
            value_2003 = clean_numeric(cells[1])
            value_2002 = clean_numeric(cells[2])
            return value_2003 + value_2002
    raise ValueError("Target row not found in table")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    total = compute_total_asset_retirement_obligations(TABLE_STR)

    # The expected answer format is a plain string
    with open(args.output, 'w') as f:
        f.write(str(total))

if __name__ == "__main__":
    main()
