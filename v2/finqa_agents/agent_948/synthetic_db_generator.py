import argparse
import sqlite3
import re

# ---------------------------------------------------------------------------
# Synthetic DB generator for the Goldman Sachs Investing & Lending segment
# ---------------------------------------------------------------------------
# The database will hold the net-revenue breakdown by category for 2010-2012.
# Tables created:
#   net_revenues(category TEXT, year INTEGER, amount_millions REAL)
# ---------------------------------------------------------------------------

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

CATEGORY_CANONICAL = {
    "icbc": "icbc",
    "equity securities ( excluding icbc )": "equity_securities_excl_icbc",
    "debt securities and loans": "debt_securities_and_loans",
    "other": "other",
    "total net revenues": "total_net_revenues",
}

YEARS = {
    1: 2012,  # column index after the first desc column
    2: 2011,
    3: 2010,
}

def _clean_numeric(cell: str) -> float:
    """Convert a table cell containing a numeric representation into a float.
    Handles $, commas, parentheses indicating negatives, etc.
    """
    cell = cell.strip()
    if not cell:
        return 0.0

    negative = False
    # Detect parentheses-style negatives, e.g. "( 517 )"
    if '(' in cell and ')' in cell:
        negative = True
    # Remove dollar signs, commas, parentheses, spaces
    cleaned = re.sub(r'[\$,]', '', cell)
    cleaned = cleaned.replace('(', '').replace(')', '').strip()
    # Detect explicit minus sign
    if cleaned.startswith('-'):
        negative = True
        cleaned = cleaned.lstrip('-').strip()
    # Some cells include explanatory tokens after the number – keep first token
    cleaned = cleaned.split()[0]
    value = float(cleaned) if cleaned else 0.0
    return -value if negative else value


def parse_markdown_table(table_text: str):
    """Parse markdown table into list[ [cell,str] ]. Skip header & separator."""
    lines = [l.strip() for l in table_text.strip().split('\n') if l.strip()]
    data = []
    for line in lines[2:]:  # skip header lines
        if not (line.startswith('|') and line.endswith('|')):
            continue
        cells = [c.strip() for c in line.split('|')[1:-1]]  # discard outer empties
        data.append(cells)
    return data


def build_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS net_revenues(
                category TEXT NOT NULL,
                year     INTEGER NOT NULL,
                amount_millions REAL NOT NULL,
                PRIMARY KEY(category, year)
            );"""
    )

    # Parse the markdown table and insert relevant rows
    rows = parse_markdown_table(TABLE_TEXT)
    for row in rows:
        raw_category = row[0].lower()
        if raw_category not in CATEGORY_CANONICAL:
            # Skip rows we don't need for answering the question
            continue
        category = CATEGORY_CANONICAL[raw_category]
        for col_idx, year in YEARS.items():
            amount = _clean_numeric(row[col_idx])
            cur.execute(
                "INSERT OR REPLACE INTO net_revenues(category, year, amount_millions) VALUES (?,?,?);",
                (category, year, amount),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
