import argparse
import re

# The scenario description and table as provided (excerpt just containing the table for parsing)
TABLE_TEXT = """
|general and administrative expenses - 2011|$ 43.1|
|-|-|
|reduction to overall pool of overhead costs ( 1 )|-11.0 ( 11.0 )|
|increased absorption of costs by wholly-owned development and leasing activities ( 2 )|-14.7 ( 14.7 )|
|reduced allocation of costs to service operations and rental operations ( 3 )|29.0|
|general and administrative expenses - 2012|$ 46.4|
"""

def extract_amount(line: str) -> float:
    """Extract a numerical monetary amount from a table cell like "$ 43.1"."""
    # remove dollar sign and any parentheses/commas
    cleaned = re.sub(r"[^0-9.\-]", "", line)
    if cleaned == "":
        raise ValueError(f"Could not extract number from line: {line}")
    return float(cleaned)

def compute_percentage_change(table_text: str) -> float:
    """Compute percentage change from 2011 to 2012 general & administrative expenses."""

    expense_2011 = None
    expense_2012 = None

    # iterate over lines
    for raw_line in table_text.splitlines():
        line = raw_line.strip().lower()
        if "general and administrative expenses - 2011" in line:
            # line format: |general and administrative expenses - 2011|$ 43.1|
            parts = raw_line.split('|')
            if len(parts) >= 3:
                expense_2011 = extract_amount(parts[2])
        elif "general and administrative expenses - 2012" in line:
            parts = raw_line.split('|')
            if len(parts) >= 3:
                expense_2012 = extract_amount(parts[2])

    if expense_2011 is None or expense_2012 is None:
        raise RuntimeError("Failed to locate both 2011 and 2012 expenses in the table.")

    change_pct = (expense_2012 - expense_2011) / expense_2011 * 100
    # Round to one decimal place as in the expected answer 7.7%
    return round(change_pct, 1)

def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in G&A expenses for 2012.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    pct_change = compute_percentage_change(TABLE_TEXT)
    answer = f"{pct_change}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()