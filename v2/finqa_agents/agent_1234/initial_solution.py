import re
import argparse

# Scenario table as provided in the task description
TABLE_STR = """
|in millions|2009|2008|2007|
|-|-|-|-|
|balance at january 1|$ -435 ( 435 )|$ -794 ( 794 )|-919 ( 919 )|
|additions based on tax positions related to current year|-28 ( 28 )|-14 ( 14 )|-12 ( 12 )|
|additions for tax positions of prior years|-82 ( 82 )|-66 ( 66 )|-30 ( 30 )|
|reductions for tax positions of prior years|72|67|74|
|settlements|174|352|112|
|expiration of statutes of limitations|2|3|5|
|currency translation adjustment|-11 ( 11 )|17|-24 ( 24 )|
|balance at december 31|$ -308 ( 308 )|$ -435 ( 435 )|$ -794 ( 794 )|
"""

def _extract_numeric(cell: str) -> int:
    """Extracts the numeric value from a markdown table cell.
    Priority: if there is a number inside parentheses – that is the absolute value we need,
    otherwise take the first signed/unsigned integer in the string.
    """
    # Try to capture a number inside parentheses first
    paren_match = re.search(r"\(\s*([\-]?\d+)\s*\)", cell)
    if paren_match:
        return int(paren_match.group(1))

    # Fallback: capture the first signed/unsigned integer
    fallback_match = re.search(r"[\-]?\d+", cell)
    if fallback_match:
        return int(fallback_match.group(0))

    raise ValueError(f"No numeric data found in cell: {cell}")


def compute_change_between_2007_and_2008(table_md: str) -> int:
    """Parses the markdown table and computes the change in the balance of
    unrecognized tax benefits between 2007 and 2008 (balance at year end)."""
    lines = [ln.strip() for ln in table_md.strip().splitlines() if ln.strip()]

    # Find the header to know the column positions (just to be explicit)
    header_idx = None
    for idx, line in enumerate(lines):
        if line.lower().startswith("|in millions"):
            header_idx = idx
            break
    if header_idx is None:
        raise RuntimeError("Header row not found in the table.")

    # Column mapping based on header row
    header_parts = [p.strip() for p in lines[header_idx].split("|") if p.strip()]
    try:
        col_2008 = header_parts.index("2008") + 1  # +1 because split includes leading empty
        col_2007 = header_parts.index("2007") + 1
    except ValueError:
        raise RuntimeError("Year columns not found in header row.")

    # Locate the row for 'balance at december 31'
    balance_row = None
    for line in lines:
        # We look for the exact text ignoring case and spaces
        if line.lower().startswith("|balance at december 31"):
            balance_row = line
            break
    if balance_row is None:
        raise RuntimeError("'balance at december 31' row not found.")

    cells = [c.strip() for c in balance_row.split("|")]

    val_2008 = _extract_numeric(cells[col_2008])
    val_2007 = _extract_numeric(cells[col_2007])

    # The change is the arithmetic difference (2008 – 2007)
    change = val_2008 - val_2007

    # The sample expects the positive magnitude
    return abs(change)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file that will contain the answer.")
    args = parser.parse_args()

    change_value = compute_change_between_2007_and_2008(TABLE_STR)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change_value))


if __name__ == "__main__":
    main()
