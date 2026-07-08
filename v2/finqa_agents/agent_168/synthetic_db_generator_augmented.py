import argparse
import sqlite3
import random

"""
Augmented Synthetic Database Generator
--------------------------------------
This script creates a richer / trickier SQLite database than the minimal one
that is strictly required to answer the question.  We break the single table
into multiple tables, add unrelated / distracting data, and duplicate the
core information in another layout that forces the agent to go through
(indirect) look-ups.

Key design choices to increase complexity while keeping the answer reachable:
1.  premiums_by_category – wide table has one row per (year, category) so the
   agent (or its tooling) must retrieve *two* rows (direct & ceded) and then
   compute the ratio.
2.  assumed_net_percentages – stores the percentage (irrelevant for our
   particular ratio) but imitates the original disclosure.
3.  company   – completely irrelevant but looks plausible.
4.  quarterly_premiums – contains 4 rows per year / category with quarterly
   data that sums up to the annual amount.  This can mis-lead a naïve agent
   that tries to aggregate but does not realise the duplication.
5.  Extra decoy years (2004–2012) with random data.

The correct data for 2008 is faithfully inserted so that the tools (in
`tools_augmented.py`) can still derive the correct answer.
"""

BASE_DATA = {
    # year : (direct, ceded, assumed, net, pct_assumed_to_net)
    2008: (16087.0, 6144.0, 3260.0, 13203.0, "25% ( 25 % )"),
    2007: (14673.0, 5834.0, 3458.0, 12297.0, "28% ( 28 % )"),
    2006: (13562.0, 5198.0, 3461.0, 11825.0, "29% ( 29 % )"),
}

CATEGORIES = [
    "direct",        # direct amount
    "ceded",         # ceded to other companies
    "assumed",       # assumed from other companies
    "net",           # net amount
]

# SQL DDL strings -----------------------------------------------------------
DDL = {
    "premiums_by_category": """
        CREATE TABLE IF NOT EXISTS premiums_by_category (
            year      INTEGER NOT NULL,
            category  TEXT    NOT NULL,
            amount    REAL    NOT NULL,
            PRIMARY KEY (year, category)
        );
    """,

    "assumed_net_percentages": """
        CREATE TABLE IF NOT EXISTS assumed_net_percentages (
            year        INTEGER PRIMARY KEY,
            percentage  TEXT NOT NULL
        );
    """,

    "companies": """
        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            domicile     TEXT NOT NULL
        );
    """,

    "quarterly_premiums": """
        CREATE TABLE IF NOT EXISTS quarterly_premiums (
            year      INTEGER NOT NULL,
            quarter   INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            category  TEXT    NOT NULL,
            amount    REAL    NOT NULL,
            PRIMARY KEY (year, quarter, category)
        );
    """,
}

# Helper functions ----------------------------------------------------------

def insert_annual_breakdown(cur, year: int, direct: float, ceded: float, assumed: float, net: float):
    """Insert rows into premiums_by_category and quarterly_premiums."""
    annual_amounts = {
        "direct": direct,
        "ceded": ceded,
        "assumed": assumed,
        "net": net,
    }

    # Insert annual rows (premiums_by_category)
    for cat, amt in annual_amounts.items():
        cur.execute(
            "INSERT OR REPLACE INTO premiums_by_category (year, category, amount) VALUES (?, ?, ?)",
            (year, cat, amt),
        )

    # Insert quarterly rows (quarterly_premiums) – split evenly just for demo
    for q in range(1, 5):
        for cat, amt in annual_amounts.items():
            cur.execute(
                "INSERT OR REPLACE INTO quarterly_premiums (year, quarter, category, amount) VALUES (?, ?, ?, ?)",
                (year, q, cat, amt / 4.0),
            )


def generate_decoy_years(cur):
    """Add additional years with random data to confuse the agent."""
    for year in range(2004, 2013):
        if year in BASE_DATA:
            # real data already inserted later
            continue
        # Produce random but plausible ranges (10k – 20k etc.)
        direct = random.uniform(10000, 20000)
        ceded = random.uniform(4000, 9000)
        assumed = random.uniform(2000, 5000)
        # ensure net ~ direct - ceded + assumed (rough approximation)
        net = direct - ceded + assumed
        insert_annual_breakdown(cur, year, direct, ceded, assumed, net)
        # Random % string
        pct = f"{random.randint(20, 35)}%"
        cur.execute(
            "INSERT OR REPLACE INTO assumed_net_percentages (year, percentage) VALUES (?, ?)",
            (year, pct),
        )


# Main generator ------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic_finance.db")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB output path")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Create tables
    for ddl in DDL.values():
        cur.execute(ddl)

    # Insert decoy companies (irrelevant)
    companies = [
        ("Alpha Re", "Bermuda"),
        ("Beta Re", "Switzerland"),
        ("Gamma Insurance", "USA"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO companies (company_name, domicile) VALUES (?, ?)", companies
    )

    # Generate decoy data first
    generate_decoy_years(cur)

    # Insert the real baseline data (overwriting decoys for 2006-2008 if any)
    for year, (direct, ceded, assumed, net, pct) in BASE_DATA.items():
        insert_annual_breakdown(cur, year, direct, ceded, assumed, net)
        cur.execute(
            "INSERT OR REPLACE INTO assumed_net_percentages (year, percentage) VALUES (?, ?)",
            (year, pct),
        )

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
