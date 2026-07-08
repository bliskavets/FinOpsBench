import argparse
import sqlite3
from pathlib import Path

"""
Augmented Synthetic DB Generator for the collateralized-agreements scenario
-------------------------------------------------------------------------
Compared with the initial (minimal) generator, this augmented version
introduces a richer relational structure intended to increase the number of
hops an agent must traverse to obtain the required numbers.  In particular
we now have three tables:

1. collateralized_categories
     category_id   INTEGER  PRIMARY KEY
     canonical_name TEXT    Unique, human-readable canonical descriptor
     group_name     TEXT    Optional higher-level grouping (e.g. "agreements")
     is_active      INTEGER 0/1 flag

2. collateralized_aliases
     alias_id     INTEGER  PRIMARY KEY
     category_id  INTEGER  FK -> collateralized_categories(category_id)
     alias_text   TEXT     Different spellings / abbreviations that might
                            appear in disclosures (spaces removed, numbers,
                            typos, etc.)

3. collateralized_amounts
     category_id   INTEGER  FK -> collateralized_categories(category_id)
     fiscal_year   INTEGER  (e.g. 2012)
     amount_mil    INTEGER  Amount in *millions* of USD
     PRIMARY KEY (category_id, fiscal_year)

The *correct* information needed for the target question is stored in the
rows where canonical_name == "securities purchased under agreements to resell"
for fiscal_year 2012 and 2011 with 141 334 and 187 789 (millions) respectively.

Additional rows are inserted for other categories, aliases and extra fiscal
years to create potential distractions.
"""

# -----------------------------------------------------------------------------
# Schema helpers
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS collateralized_categories (
            category_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name TEXT    NOT NULL UNIQUE,
            group_name     TEXT,
            is_active      INTEGER NOT NULL DEFAULT 1
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS collateralized_aliases (
            alias_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            alias_text   TEXT    NOT NULL,
            FOREIGN KEY (category_id)
                REFERENCES collateralized_categories(category_id)
                ON DELETE CASCADE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS collateralized_amounts (
            category_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_mil  INTEGER NOT NULL,
            PRIMARY KEY (category_id, fiscal_year),
            FOREIGN KEY (category_id)
                REFERENCES collateralized_categories(category_id)
                ON DELETE CASCADE
        );
        """
    )

    conn.commit()

# -----------------------------------------------------------------------------
# Data population helpers
# -----------------------------------------------------------------------------

def _insert_category(cur, canonical_name: str, group_name: str | None = None, is_active: int = 1) -> int:
    cur.execute(
        """
        INSERT INTO collateralized_categories (canonical_name, group_name, is_active)
        VALUES (?, ?, ?)
        ON CONFLICT(canonical_name) DO UPDATE SET group_name=excluded.group_name
        RETURNING category_id;
        """,
        (canonical_name, group_name, is_active),
    )
    category_id = cur.fetchone()[0]
    return category_id


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Categories & aliases
    # ------------------------------------------------------------------
    categories_info = [
        (
            "securities purchased under agreements to resell",
            "collateralized agreements",
            [
                "securities_purchased_under_agreements_to_resell",  # snake
                "Securities Purchased Under Agreements to Resell",  # caps
                "securities purchased – agreements to resell",      # dash
                "reverse repo purchases"                             # industry slang
            ],
        ),
        (
            "securities borrowed",
            "collateralized agreements",
            ["securities_borrowed", "Securities Borrowed"],
        ),
        (
            "securities sold under agreements to repurchase",
            "collateralized financings",
            ["securities_sold_under_agreements_to_repurchase", "repurchase agreements"],
        ),
        (
            "securities loaned",
            "collateralized financings",
            ["securities_loaned"],
        ),
        # Extra distractor category not relevant for the question
        (
            "derivative contracts cleared",
            "other activities",
            ["derivative_contracts_cleared", "Cleared Derivatives"],
        ),
    ]

    category_id_map: dict[str, int] = {}

    for canonical, group, aliases in categories_info:
        cid = _insert_category(cur, canonical, group)
        category_id_map[canonical] = cid
        for a in aliases:
            cur.execute(
                """
                INSERT INTO collateralized_aliases (category_id, alias_text)
                VALUES (?, ?);
                """,
                (cid, a.lower()),
            )

    # ------------------------------------------------------------------
    # Amounts – include multiple fiscal years to increase complexity
    # ------------------------------------------------------------------
    amounts_data = []
    # Target category values (in millions)
    target_cid = category_id_map["securities purchased under agreements to resell"]
    amounts_data.extend([
        (target_cid, 2010, 165000),  # noise
        (target_cid, 2011, 187789),  # needed (older)
        (target_cid, 2012, 141334),  # needed (newer)
        (target_cid, 2013, 130500),  # noise
    ])

    # Other categories – fabricated numbers
    import random
    random.seed(42)
    for canonical, cid in [(k, v) for k, v in category_id_map.items() if k != "securities purchased under agreements to resell"]:
        for yr in (2010, 2011, 2012, 2013):
            amt = random.randint(5_000, 200_000)
            amounts_data.append((cid, yr, amt))

    cur.executemany(
        """
        INSERT OR REPLACE INTO collateralized_amounts (category_id, fiscal_year, amount_mil)
        VALUES (?, ?, ?);
        """,
        amounts_data,
    )

    conn.commit()

# -----------------------------------------------------------------------------
# Entry point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic SQLite database for the collateralized-agreements question."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # keep generation idempotent

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()
