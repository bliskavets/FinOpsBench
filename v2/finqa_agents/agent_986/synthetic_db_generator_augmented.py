import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# A more elaborate version of the tiny finance DB created in the basic setup.
# The goal is to introduce additional structure (multiple tables, noisy rows,
# aliases, etc.) while preserving a reliable path to the information required
# for the question that will be asked of an agent.
# -----------------------------------------------------------------------------
# The data model now consists of three tables:
#   1. obligation_categories  : one row per category ("purchase obligations", …)
#   2. obligation_payments    : one row per category *and* time-bucket
#   3. obligation_category_totals : total per category (redundant but realistic)
#
# Extra / "noise" categories are included to increase search space.
# Aliases are stored in obligation_category_aliases (not exposed as a public
# tool) to make it possible to look up a category under different spellings.
# -----------------------------------------------------------------------------

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Master list of categories
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            is_primary  INTEGER NOT NULL DEFAULT 0     -- 1 == the four main categories + aggregated total
        );
        """
    )

    # 2. Payments broken down by maturity bucket
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_payments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            term_bucket     TEXT NOT NULL,           -- e.g. '<1y', '1-3y', …
            amount          INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES obligation_categories(id)
        );
        """
    )

    # 3. Redundant totals per category ( mirrors real-world DB designs )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_category_totals (
            category_id     INTEGER PRIMARY KEY,
            total_amount    INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES obligation_categories(id)
        );
        """
    )

    # 4. Optional alias lookup table (internal only)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_category_aliases (
            alias           TEXT PRIMARY KEY,
            category_id     INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES obligation_categories(id)
        );
        """
    )

    conn.commit()


# -----------------------------------------------------------------------------
# Helpers to insert data conveniently
# -----------------------------------------------------------------------------

def _insert_category(cur: sqlite3.Cursor, name: str, *, is_primary: bool = False) -> int:
    cur.execute(
        "INSERT OR IGNORE INTO obligation_categories(name, is_primary) VALUES(?, ?);",
        (name, int(is_primary)),
    )
    cur.execute("SELECT id FROM obligation_categories WHERE name=?;", (name,))
    return cur.fetchone()[0]


def _insert_alias(cur: sqlite3.Cursor, alias: str, category_id: int):
    cur.execute(
        "INSERT OR IGNORE INTO obligation_category_aliases(alias, category_id) VALUES(?, ?);",
        (alias, category_id),
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ----------------------------------------------------------------------------------
    # Core data copied from the original scenario ( amounts in millions )
    # ----------------------------------------------------------------------------------
    core_rows: Dict[str, Tuple[int, int, int, int]] = {
        "long-term debt": (0, 2500, 6000, 8500),
        "operating leases": (610, 1200, 1056, 1855),
        "purchase obligations": (18616, 0, 0, 0),
        "other obligations": (1081, 248, 16, 3),
    }

    # We will also inject a couple of unrelated / noise categories.
    noise_rows: Dict[str, Tuple[int, int, int, int]] = {
        "service contracts": (150, 400, 350, 100),
        "hedging derivatives": (200, 300, 150, 50),
        "warranty reserves": (75, 120, 90, 60),
    }

    # Combine and flag primary vs. noise
    all_rows: List[Tuple[str, Tuple[int, int, int, int], bool]] = []
    for k, v in core_rows.items():
        all_rows.append((k, v, True))
    for k, v in noise_rows.items():
        all_rows.append((k, v, False))

    # Insert categories & per-bucket payments
    for name, buckets, is_primary in all_rows:
        c_id = _insert_category(cur, name, is_primary=is_primary)
        for bucket_name, amount in zip(("<1y", "1-3y", "4-5y", ">5y"), buckets):
            cur.execute(
                """
                INSERT INTO obligation_payments(category_id, term_bucket, amount)
                VALUES (?, ?, ?);
                """,
                (c_id, bucket_name, amount),
            )
        # insert total
        total_amount = sum(buckets)
        cur.execute(
            "INSERT OR REPLACE INTO obligation_category_totals(category_id, total_amount) VALUES(?, ?);",
            (c_id, total_amount),
        )

        # add a few alias spellings for realism ( only for core categories )
        if is_primary:
            short_alias = name.replace(" obligations", "")
            _insert_alias(cur, short_alias, c_id)

    # ----------------------------------------------------------------------------------
    # Add the aggregated "total" category that equals the sum of the four primary ones.
    # ----------------------------------------------------------------------------------
    # Compute the grand total from the existing rows just inserted.
    cur.execute(
        """
        SELECT SUM(total_amount)
        FROM obligation_category_totals AS t
        JOIN obligation_categories AS c ON c.id = t.category_id
        WHERE c.is_primary = 1 AND c.name NOT LIKE 'total';
        """
    )
    grand_total = cur.fetchone()[0]

    total_cat_id = _insert_category(cur, "total", is_primary=True)
    # store a single payment row with a pseudo bucket 'ALL' for the total
    cur.execute(
        "INSERT INTO obligation_payments(category_id, term_bucket, amount) VALUES(?, ?, ?);",
        (total_cat_id, "ALL", grand_total),
    )
    cur.execute(
        "INSERT OR REPLACE INTO obligation_category_totals(category_id, total_amount) VALUES(?, ?);",
        (total_cat_id, grand_total),
    )

    conn.commit()


# -----------------------------------------------------------------------------
# Entry-point when run from the CLI
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
