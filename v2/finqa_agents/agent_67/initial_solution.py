import argparse
import re
from typing import List, Dict

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def clean_money(value: str) -> int:
    """Convert a money string like "$ 5,320" to an int 5320"""
    value = value.replace("$", "").replace(",", "").strip()
    value = value.replace("(", "-").replace(")", "")
    return int(value) if value else 0


def parse_markdown_table(markdown: str) -> List[Dict[str, str]]:
    """Parse a pipe-delimited markdown table **without** external libraries.

    Args:
        markdown: The raw markdown table string.
    Returns:
        A list of row-dicts mapping column headers to cell strings.
    """
    lines = [ln.strip() for ln in markdown.strip().splitlines() if ln.strip()]
    # Keep only lines that look like table rows (start & end with '|').
    lines = [ln for ln in lines if ln.startswith("|") and ln.endswith("|")]

    if len(lines) < 3:
        raise ValueError("Table appears to be incomplete or malformed")

    header_parts = [h.strip() for h in lines[0].split("|")[1:-1]]
    rows: List[Dict[str, str]] = []

    # Skip header line and the separator line (---)
    for ln in lines[2:]:
        parts = [p.strip() for p in ln.split("|")[1:-1]]
        # Pad in case of ragged rows
        while len(parts) < len(header_parts):
            parts.append("")
        row_dict = dict(zip(header_parts, parts))
        rows.append(row_dict)
    return rows


def compute_percentage(table_markdown: str) -> str:
    """Compute the required percentage from the markdown table."""
    rows = parse_markdown_table(table_markdown)
    # Locate the row where contractual obligation == operating leases (case-insensitive)
    op_row = None
    for row in rows:
        if row["contractual obligation"].lower() == "operating leases":
            op_row = row
            break
    if op_row is None:
        raise ValueError("Operating leases row not found in the table")

    total = clean_money(op_row["payments due by period total"])
    due_lt_year = clean_money(op_row["payments due by period less than 1 year"])
    if total == 0:
        raise ValueError("Total amount cannot be zero")

    pct = round((due_lt_year / total) * 100)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Embedded table (hard-coded for the initial solution step only)
# ---------------------------------------------------------------------------
TABLE = """
|contractual obligation|payments due by period total|payments due by period less than 1 year|payments due by period 1 2013 3 years|payments due by period 1 2013 5 years|payments due by period more than 5 years|
|-|-|-|-|-|-|
|operating leases|$ 37899|$ 5,320|$ 10410|$ 9371|$ 12798|
|total|$ 37899|$ 5320|$ 10410|$ 9371|$ 12798|
"""


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute answer for step-1 and write to output file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = compute_percentage(TABLE)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
