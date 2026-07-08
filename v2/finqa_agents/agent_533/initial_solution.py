import argparse
import re

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def parse_markdown_table(table_md: str):
    """Parse a simple GitHub-style markdown table into (header, rows).

    Args:
        table_md: Raw markdown of the table, **including** the header and the
            alignment/separator row (the row full of dashes).
    Returns:
        header (List[str]), rows (List[List[str]])
    """
    # Keep non-empty lines only
    lines = [ln.strip() for ln in table_md.strip().splitlines() if ln.strip()]
    if len(lines) < 2:
        raise ValueError("Malformed markdown table: missing lines")

    # Header row → split on '|', drop the outer blanks produced by leading &
    # trailing pipes. Same for data rows.
    header_parts = [cell.strip() for cell in lines[0].split('|') if cell.strip()]

    data_rows = []
    # Skip the separator line (2nd line)
    for ln in lines[2:]:
        parts = [cell.strip() for cell in ln.split('|') if cell.strip()]
        # Guard against ragged rows
        if len(parts) == len(header_parts):
            data_rows.append(parts)
    return header_parts, data_rows


def clean_number(cell: str) -> int:
    """Convert a table cell that contains a currency/number into int."""
    cell = cell.replace('$', '').replace(',', '').strip()
    # Some cells might have parentheses or other decorations – strip them.
    cell = cell.replace('(', '-').replace(')', '')
    if cell == '' or cell == '-':
        return 0
    return int(float(cell))


def total_allowance_borrowed_funds(table_md: str) -> int:
    """Return the **total** (all years summed) for the required row."""
    header, rows = parse_markdown_table(table_md)
    target_row = None
    for row in rows:
        label = row[0].lower()
        if 'allowance for borrowed funds used during construction' in label:
            target_row = row
            break
    if target_row is None:
        raise ValueError("Target row not found in markdown table")

    # All numeric columns sit after the first (label) column
    numbers = [clean_number(cell) for cell in target_row[1:]]
    return sum(numbers)

# ---------------------------------------------------------------------------
# Embedded scenario snippet (contains the relevant markdown table)
# ---------------------------------------------------------------------------

SCENARIO_TEXT = """
investment tax credits have been deferred by the regulated utility subsidiaries and are being amortized to income over the average estimated service lives of the related assets .
...
----
Table:

||2018|2017|2016|
|-|-|-|-|
|allowance for other funds used during construction|$ 24|$ 19|$ 15|
|allowance for borrowed funds used during construction|13|8|6|
----
... (rest of scenario omitted)"""

# Instead of writing a fragile regex to carve out the table, we know the exact
# markdown table layout and can grab it deterministically by searching for the
# opening line that starts with "||" and the closing "----" delimiter.

def extract_table(text: str) -> str:
    """Extract markdown table lying between a line that starts with '||' and the
    next standalone line consisting solely of dashes (----)."""
    lines = text.splitlines()
    start_idx = None
    end_idx = None
    for idx, ln in enumerate(lines):
        if ln.strip().startswith('||'):
            start_idx = idx
            break
    if start_idx is None:
        raise ValueError("Could not locate beginning of markdown table")
    for j in range(start_idx + 1, len(lines)):
        if lines[j].strip() == '----':
            end_idx = j
            break
    if end_idx is None:
        raise ValueError("Could not locate end of markdown table")
    return '\n'.join(lines[start_idx:end_idx])

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute answer for FinQA task")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    table_md = extract_table(SCENARIO_TEXT)
    answer_int = total_allowance_borrowed_funds(table_md)
    answer_str = str(answer_int)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
