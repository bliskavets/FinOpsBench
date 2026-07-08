import argparse
import os
import sqlite3
from datetime import datetime, timezone

"""
Synthetic DB Generator – Augmented Version (FIXED)
-------------------------------------------------
The previous version of this script failed when an *older* minimal database
already existed under the same file-name (``synthetic_finance.db``).  Because
SQLite will keep the *original* table definition when the statement
``CREATE TABLE IF NOT EXISTS membership_stats (...)`` is executed, the schema
mismatch (missing ``category_id`` column) triggered an *OperationalError* when
new rows were inserted.

Fixes & improvements
====================
1. Always **drop** the tables (`membership_stats`, `categories`, `aliases`) if
   they already exist so that we can recreate them with the **augmented**
   schema.
2. Use **timezone-aware** UTC timestamps to silence the `DeprecationWarning`.
3. Maintain the same DB path (``synthetic_finance.db``) so that downstream code
   does not need any change.
"""

# ---------------------------------------------------------------------------
# Schema creation helpers
# ---------------------------------------------------------------------------

def drop_existing_tables(conn: sqlite3.Connection):
    """Remove legacy/minimal tables, if they are present."""
    conn.executescript(
        """
        DROP TABLE IF EXISTS membership_stats;
        DROP TABLE IF EXISTS categories;
        DROP TABLE IF EXISTS aliases;
        """
    )
    conn.commit()


def create_schema(conn: sqlite3.Connection):
    """Create the augmented schema from scratch."""
    conn.executescript(
        """
        CREATE TABLE categories (
            category_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name  TEXT UNIQUE NOT NULL,
            category_group TEXT,
            created_at     TEXT
        );

        CREATE TABLE aliases (
            alias        TEXT PRIMARY KEY,
            category_id  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );

        CREATE TABLE membership_stats (
            category_id     INTEGER NOT NULL,
            membership_type TEXT NOT NULL,
            year            INTEGER NOT NULL,
            segment         TEXT NOT NULL,
            members         INTEGER NOT NULL,
            PRIMARY KEY (category_id, membership_type, year, segment),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Data seeding helpers
# ---------------------------------------------------------------------------

def seed_categories_and_aliases(conn: sqlite3.Connection):
    categories = [
        ("Smart Plans and Other Consumer Membership", "consumer_choice"),
        ("Other Commercial Membership", "commercial"),
        ("HMO Standard", "traditional"),  # noise
        ("PPO Basic", "traditional"),     # noise
    ]

    now_ts = datetime.now(timezone.utc).isoformat()
    inserted_ids = {}
    for name, group in categories:
        conn.execute(
            "INSERT INTO categories(category_name, category_group, created_at) VALUES (?, ?, ?)",
            (name, group, now_ts),
        )
        cur = conn.execute("SELECT category_id FROM categories WHERE category_name = ?", (name,))
        inserted_ids[name] = cur.fetchone()[0]

    alias_rows = [
        ("smart", inserted_ids["Smart Plans and Other Consumer Membership"]),
        ("smart consumer", inserted_ids["Smart Plans and Other Consumer Membership"]),
        ("smart plans", inserted_ids["Smart Plans and Other Consumer Membership"]),
        ("ocm", inserted_ids["Other Commercial Membership"]),
        ("hmo", inserted_ids["HMO Standard"]),
        ("ppo", inserted_ids["PPO Basic"]),
    ]
    conn.executemany("INSERT INTO aliases(alias, category_id) VALUES (?, ?)", alias_rows)
    conn.commit()

    return inserted_ids  # helpful for downstream seeding


def seed_membership_stats(conn: sqlite3.Connection, category_ids: dict):
    """Populate *membership_stats* with both relevant and distracting rows."""

    SMART_FULLY_INSURED = 327_900
    SMART_TOTAL_COMM = 564_700

    rows = [
        # Relevant 2007 commercial_medical numbers
        (category_ids["Smart Plans and Other Consumer Membership"], "fully_insured", 2007, "commercial_medical", SMART_FULLY_INSURED),
        (category_ids["Smart Plans and Other Consumer Membership"], "total_commercial_medical", 2007, "commercial_medical", SMART_TOTAL_COMM),

        # Same category – irrelevant rows (different year / segment)
        (category_ids["Smart Plans and Other Consumer Membership"], "fully_insured", 2006, "commercial_medical", 310_000),
        (category_ids["Smart Plans and Other Consumer Membership"], "total_commercial_medical", 2006, "commercial_medical", 540_000),
        (category_ids["Smart Plans and Other Consumer Membership"], "fully_insured", 2007, "medicare", 45_000),

        # Noise from other categories
        (category_ids["Other Commercial Membership"], "fully_insured", 2007, "commercial_medical", 1_480_700),
        (category_ids["Other Commercial Membership"], "total_commercial_medical", 2007, "commercial_medical", 2_886_900),
        (category_ids["HMO Standard"], "fully_insured", 2007, "commercial_medical", 500_000),
        (category_ids["PPO Basic"], "fully_insured", 2007, "commercial_medical", 430_000),
    ]

    conn.executemany(
        """
        INSERT INTO membership_stats (category_id, membership_type, year, segment, members)
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB (fixed version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        # Ensure we start with a clean slate so the new schema is applied.
        drop_existing_tables(conn)
        create_schema(conn)
        cid_map = seed_categories_and_aliases(conn)
        seed_membership_stats(conn, cid_map)

    print(f"Augmented synthetic database successfully generated at: {db_path}")


if __name__ == "__main__":
    main()
