import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* version of the synthetic-database generator takes the very
simple single-table design from the initial environment and turns it into a
more realistic, multi-table schema that introduces extra (distractor) data and
explicit dimensions (category + period).  The goal is to lengthen the path an
agent must follow while still keeping the correct answer reachable.

Schema Overview
===============
1. lease_categories
   • category_id INTEGER PRIMARY KEY
   • name TEXT UNIQUE NOT NULL   -- e.g. "operating", "finance", "short-term"

2. periods
   • period_id INTEGER PRIMARY KEY
   • label TEXT UNIQUE NOT NULL  -- e.g. "2012", "2017 and thereafter", …
   • is_aggregate INTEGER NOT NULL CHECK (is_aggregate IN (0,1))
   • sort_order INTEGER NOT NULL -- for consistent ordering if needed

3. lease_payments
   • payment_id INTEGER PRIMARY KEY
   • period_id  INTEGER NOT NULL REFERENCES periods(period_id)
   • category_id INTEGER NOT NULL REFERENCES lease_categories(category_id)
   • amount_thousands INTEGER NOT NULL           -- *in thousands*

Extra Data / Distractors
========================
• In addition to the relevant "operating" category, we create two more lease
  categories ("finance" & "short-term") each with their own randomised values.
• A few *irrelevant* period rows (e.g., "2011") are inserted so that the agent
  must correctly pick "2012" rather than simply taking the first row.
• For the aggregate rows we create **two** totals per category:
    – "total future minimum lease payments" (relevant to the task)
    – "total finance lease payments" (distractor)

Despite these complexities, the correct percentage (12.4 %) can still be
computed by:  (amount_thousands for 2012, operating) / (amount_thousands for
"total future minimum lease payments", operating).
"""

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh to keep the script idempotent

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE lease_categories (
            category_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE periods (
            period_id INTEGER PRIMARY KEY,
            label TEXT UNIQUE NOT NULL,
            is_aggregate INTEGER NOT NULL CHECK (is_aggregate IN (0,1)),
            sort_order INTEGER NOT NULL
        );

        CREATE TABLE lease_payments (
            payment_id INTEGER PRIMARY KEY,
            period_id INTEGER NOT NULL REFERENCES periods(period_id),
            category_id INTEGER NOT NULL REFERENCES lease_categories(category_id),
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed dimensions
    # ------------------------------------------------------------------
    categories = [
        (1, "operating"),
        (2, "finance"),
        (3, "short-term"),
    ]
    cur.executemany("INSERT INTO lease_categories(category_id, name) VALUES (?, ?);", categories)

    # Helper list of (label, is_aggregate, sort_order)
    period_rows = [
        ("2011", 0, 1),               # noise – irrelevant to the question
        ("2012", 0, 2),
        ("2013", 0, 3),
        ("2014", 0, 4),
        ("2015", 0, 5),
        ("2016", 0, 6),
        ("2017 and thereafter", 0, 7),
        ("total future minimum lease payments", 1, 8),    # relevant aggregate
        ("total finance lease payments", 1, 9),            # distractor aggregate
    ]
    cur.executemany(
        "INSERT INTO periods(label, is_aggregate, sort_order) VALUES (?, ?, ?);",
        period_rows,
    )

    # Map period label → id for convenience
    cur.execute("SELECT label, period_id FROM periods;")
    period_id_map = {label: pid for label, pid in cur.fetchall()}

    # Map category name → id
    cur.execute("SELECT name, category_id FROM lease_categories;")
    cat_id_map = {name: cid for name, cid in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert lease payment facts (amounts are *in thousands*)
    # ------------------------------------------------------------------

    # Authoritative numbers for OPERATING category (taken from disclosure)
    operating_amounts = {
        "2012": 22926,
        "2013": 23470,
        "2014": 26041,
        "2015": 24963,
        "2016": 18734,
        "2017 and thereafter": 69044,
        "total future minimum lease payments": 185178,
    }

    payment_rows = []
    for label, amount in operating_amounts.items():
        payment_rows.append(
            (
                period_id_map[label],
                cat_id_map["operating"],
                amount,
            )
        )

    # Add *distractor* numbers for FINANCE and SHORT-TERM categories.
    # They are randomly chosen but deterministic to keep the DB reproducible.
    finance_amounts = {
        "2012": 8000,
        "2013": 7500,
        "2014": 7200,
        "2015": 6900,
        "2016": 6500,
        "2017 and thereafter": 30000,
        "total finance lease payments": 67200,
    }

    short_term_amounts = {
        "2012": 1500,
        "2013": 1400,
        "2014": 1200,
        "2015": 1000,
        "2016": 900,
        "2017 and thereafter": 4000,
        "total future minimum lease payments": 10000,  # irrelevant aggregate
    }

    # Helper to append rows for a given mapping
    def _append_rows(amount_dict: dict, category_name: str):
        for lbl, amt in amount_dict.items():
            payment_rows.append((period_id_map[lbl], cat_id_map[category_name], amt))

    _append_rows(finance_amounts, "finance")
    _append_rows(short_term_amounts, "short-term")

    cur.executemany(
        "INSERT INTO lease_payments(period_id, category_id, amount_thousands) VALUES (?, ?, ?);",
        payment_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic_finance.db with a richer schema & distractor data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
    print(f"Augmented synthetic finance DB created at '{args.output}'.")


if __name__ == "__main__":
    main()
