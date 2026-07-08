import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
#  Synthetic (augmented) finance database generator
# ---------------------------------------------------------------------------
#  The previous, "minimal" DB had a single table.  We now introduce a richer
#  relational structure featuring:
#    • Multiple companies (only one of which is relevant to the task).
#    • Asset-category normalisation via a separate reference table.
#    • Per-period investment facts (several periods, only one is relevant).
#    • An audit trail table that records arbitrary adjustments (noise).
#
#  The target information used to answer the question is stored for:
#        company       = "Duke Realty Corporation"
#        period_label  = "2009-04-01 acquisition"
#  The data remain identical numerically to the disclosure (amounts in USD
#  thousands).  Additional rows serve as distractors.
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE companies (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_categories (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            label    TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE investments (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id       INTEGER NOT NULL,
            period_label     TEXT NOT NULL,          -- e.g. "FY-2008", "2009-04-01 acquisition"
            asset_category   INTEGER NOT NULL,       -- FK to asset_categories.id
            amount           INTEGER NOT NULL,       -- stored in thousands USD

            FOREIGN KEY (company_id)     REFERENCES companies(id),
            FOREIGN KEY (asset_category) REFERENCES asset_categories(id)
        );
        """
    )

    # Optional: Audit noise (irrelevant to the answer)
    cur.execute(
        """
        CREATE TABLE audit_trail (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            investment_id INTEGER NOT NULL,
            adjustment    INTEGER NOT NULL,
            comment       TEXT,
            FOREIGN KEY (investment_id) REFERENCES investments(id)
        );
        """
    )

    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection):
    """Insert companies and asset categories."""
    companies = [
        "Duke Realty Corporation",          # relevant
        "Acme Property Group",             # distractor
        "Global Estates PLC"               # distractor
    ]

    categories = [
        "operating rental properties",
        "undeveloped land",
        "construction in progress",
        "lease related intangibles",   # distractors help clutter the DB
        "total real estate investments"
    ]

    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO companies (name) VALUES (?);", [(c,) for c in companies])
    cur.executemany("INSERT OR IGNORE INTO asset_categories (label) VALUES (?);", [(c,) for c in categories])
    conn.commit()


def _id_lookup(conn: sqlite3.Connection, table: str, column: str, value: str) -> int:
    cur = conn.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value '{value}' not found in {table}.{column}")
    return row[0]


def populate_investments(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper lambdas to fetch foreign-key IDs quickly
    company_id = lambda name: _id_lookup(conn, "companies", "name", name)
    cat_id     = lambda label: _id_lookup(conn, "asset_categories", "label", label)

    # 1) Relevant acquisition period for Duke Realty
    duke_id = company_id("Duke Realty Corporation")
    period  = "2009-04-01 acquisition"

    investment_rows = [
        # (company_id, period_label, asset_category, amount)
        (duke_id, period, cat_id("operating rental properties"),   176_038),
        (duke_id, period, cat_id("undeveloped land"),               6_500),
        (duke_id, period, cat_id("total real estate investments"), 182_538),
        # Add some irrelevant Duke Realty periods with noisy values
        (duke_id, "FY-2008", cat_id("operating rental properties"), random.randint(120_000, 150_000)),
        (duke_id, "FY-2008", cat_id("total real estate investments"), random.randint(160_000, 190_000)),
    ]

    # 2) Completely irrelevant companies & periods
    for comp in ["Acme Property Group", "Global Estates PLC"]:
        cid = company_id(comp)
        for prd in ["FY-2008", "FY-2009", "FY-2010"]:
            investment_rows.extend(
                [
                    (cid, prd, cat_id("operating rental properties"),   random.randint(50_000, 200_000)),
                    (cid, prd, cat_id("undeveloped land"),               random.randint(2_000, 10_000)),
                    (cid, prd, cat_id("total real estate investments"), random.randint(60_000, 250_000)),
                ]
            )

    cur.executemany(
        """
        INSERT INTO investments (company_id, period_label, asset_category, amount)
        VALUES (?, ?, ?, ?);
        """,
        investment_rows,
    )

    # Populate the audit_trail with arbitrary adjustments for confusion only
    investment_ids = [row[0] for row in cur.execute("SELECT id FROM investments;").fetchall()]
    audit_rows = [
        (inv_id, random.randint(-500, 500), "year-end true-up")
        for inv_id in random.sample(investment_ids, k=min(30, len(investment_ids)))
    ]
    cur.executemany(
        "INSERT INTO audit_trail (investment_id, adjustment, comment) VALUES (?, ?, ?);",
        audit_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (hard mode).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file that will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)

    # Ensure idempotency
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_investments(conn)

    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
