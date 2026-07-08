import argparse
import os
import random
import sqlite3

"""
synthetic_db_generator_augmented.py
----------------------------------
This script generates a *richer* SQLite database than the minimal one used in
previous steps.  The goal is to force an agent to perform a multi-hop
reasoning chain (e.g., summing quarterly figures, joining via lookup tables)
while still keeping the ground-truth answer accessible.

Schema overview
===============
1. category(id, name)                – Normalised list of line-item names
2. quarter(id, year, quarter)        – 4 quarters for each fiscal year
3. financials(id, category_id, quarter_id, amount_millions)

Only quarterly data are stored; there are *no* pre-aggregated yearly totals
for the key line item »debt securities and loans«.  Therefore, to recover the
value for any year one must first pull the four quarterly rows and then
aggregate them.

Additional decoy categories and extra years (2011-2016) are inserted to make
the environment more challenging.

Important ground-truth numbers (expressed in $ millions):
    2013  ->  2044
    2014  ->  2264   <--- the MAX and therefore the correct answer
    2015  ->  1655
These totals are split across quarters with slight random variation but always
sum exactly to the figures above.
"""

def create_db(db_path: str) -> None:
    """Create and populate the augmented SQLite database."""
    # Ensure idempotency: remove any existing file first
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE category (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE quarter (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            UNIQUE(year, quarter)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financials (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id    INTEGER NOT NULL,
            quarter_id     INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES category(id),
            FOREIGN KEY(quarter_id)  REFERENCES quarter(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Reference data – categories & quarters
    # ------------------------------------------------------------------
    categories = [
        "debt securities and loans",
        "equity securities",
        "total net revenues",
        "operating expenses",
        "pre-tax earnings",
        "cash and equivalents",
        "liabilities",
        "trading and liquidity",
        "risk weighted assets",
    ]
    for cat in categories:
        cur.execute("INSERT INTO category(name) VALUES (?)", (cat,))

    for year in range(2011, 2017):  # 2011-2016 inclusive
        for q in range(1, 5):
            cur.execute(
                "INSERT INTO quarter(year, quarter) VALUES (?, ?)",
                (year, q),
            )

    # Helper lambdas for quick look-ups
    cat_id = lambda name: cur.execute(
        "SELECT id FROM category WHERE name = ?", (name,)
    ).fetchone()[0]

    quarter_id = lambda y, q: cur.execute(
        "SELECT id FROM quarter WHERE year = ? AND quarter = ?", (y, q)
    ).fetchone()[0]

    # ------------------------------------------------------------------
    # Ground-truth quarterly allocations for the key category
    # ------------------------------------------------------------------
    debt_year_totals = {2013: 2044, 2014: 2264, 2015: 1655}

    rng = random.Random(12345)  # deterministic randomness

    for yr, total in debt_year_totals.items():
        base = total // 4  # integer division for baseline
        residual = total - base * 4  # distribute the leftover 0-3 units
        amounts = [base] * 4
        for i in range(residual):
            amounts[i] += 1
        rng.shuffle(amounts)  # introduce slight order variation

        for qtr in range(1, 5):
            cur.execute(
                """
                INSERT INTO financials(category_id, quarter_id, amount_millions)
                VALUES (?, ?, ?)
                """,
                (cat_id("debt securities and loans"), quarter_id(yr, qtr), amounts[qtr - 1]),
            )

    # ------------------------------------------------------------------
    # Populate *decoy* data – other categories & years
    # ------------------------------------------------------------------
    decoy_rng = random.Random(42)
    for cat in categories:
        if cat == "debt securities and loans":
            continue  # already handled
        cid = cat_id(cat)
        for yr in range(2011, 2017):
            for qtr in range(1, 5):
                value = decoy_rng.randint(1000, 6000)
                cur.execute(
                    "INSERT INTO financials(category_id, quarter_id, amount_millions) VALUES (?, ?, ?)",
                    (cid, quarter_id(yr, qtr), value),
                )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
