import argparse
import sqlite3
import os

# ---------------------------------------------------------------------------
# Synthetic Database Generator
# ---------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains exactly the
# information required to answer the following business-finance question:
#     "Considering the smart plans and other consumer membership, what is the
#      percentage of the fully insured among the total commercial medical plans?"
#
# The database consists of a single table `membership_stats` with three columns:
#     1. plan_category  – text identifier of the product segment
#     2. membership_type – specific metric stored (e.g. fully-insured, total)
#     3. members        – integer count of members
#
# Only the figures relevant to the question are stored so that downstream
# tooling can obtain them without exposing the entire original disclosure.
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create the database schema if it does not yet exist."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS membership_stats (
            plan_category   TEXT NOT NULL,
            membership_type TEXT NOT NULL,
            members         INTEGER NOT NULL,
            PRIMARY KEY (plan_category, membership_type)
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection):
    """Populate the table with the minimal data necessary for the task."""
    # Remove any pre-existing records for idempotency
    conn.execute("DELETE FROM membership_stats WHERE plan_category = 'smart';")

    rows = [
        ("smart", "fully_insured", 327_900),   # Fully-insured smart plans members
        ("smart", "total_commercial_medical", 564_700),  # Total smart plans members
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO membership_stats(plan_category, membership_type, members) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the membership question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure directory exists if a path with folders is provided
    db_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    # Create & seed database
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        insert_seed_data(conn)

    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
