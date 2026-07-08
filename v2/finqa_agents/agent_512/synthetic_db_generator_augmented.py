import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* database generator builds a significantly more elaborate
schema than the minimal version.  It introduces indirection (lookup tables),
multiple years of data, and per-rate adjustments to make the reasoning path
longer and more error-prone for an autonomous agent while still keeping the
true answer reachable.

Schema (high-level):
1. categories            – lookup table of tax-rate categories
2. tax_rates             – base percentage values (per category & year)
3. rate_adjustments      – optional +/- adjustments applied to a tax_rate

Only one category/year pair is ultimately relevant to the question, but many
irrelevant rows are added to create noise.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

CATEGORY_NAMES: List[str] = [
    "statutory tax rate",
    "effects of foreign operations (a)",
    "state and local income taxes after federal income tax effects",
    "other federal tax effects",
    "effective tax rate",
    # Extra distractor categories
    "environmental tax credit impact",
    "research & development incentive",
    "amortization of deferred items",
]

YEARS: List[int] = [2000, 2001, 2002, 2003, 2004]

# Base percentages for the *relevant* category (index aligns with YEARS list)
STATE_LOCAL_BASE_PCTS = {
    2001: 3.0,
    2002: 3.9,
    2003: 2.2,
}


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS tax_rates (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            base_percentage REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS rate_adjustments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            rate_id     INTEGER NOT NULL,
            adj_type    TEXT NOT NULL,
            value       REAL NOT NULL,
            FOREIGN KEY (rate_id) REFERENCES tax_rates(id)
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_categories(cur: sqlite3.Cursor) -> None:
    cur.executemany(
        "INSERT INTO categories (name) VALUES (?);",
        [(name,) for name in CATEGORY_NAMES],
    )


def random_pct(base: float, jitter: float = 0.5) -> float:
    """Return *base* plus/minus up to *jitter* percentage points."""
    return round(base + random.uniform(-jitter, jitter), 2)


def populate_tax_rates(cur: sqlite3.Cursor) -> None:
    # Build mapping name -> id
    cur.execute("SELECT id, name FROM categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    for cat_name in CATEGORY_NAMES:
        for yr in YEARS:
            # Determine base percentage.
            if (
                cat_name == "state and local income taxes after federal income tax effects"
                and yr in STATE_LOCAL_BASE_PCTS
            ):
                base = STATE_LOCAL_BASE_PCTS[yr]
            else:
                # Random plausible percentage between -5 and 40 for distractors
                base = round(random.uniform(-5, 40), 2)

            cur.execute(
                "INSERT INTO tax_rates (category_id, year, base_percentage) VALUES (?, ?, ?);",
                (cat_map[cat_name], yr, base),
            )


def populate_adjustments(cur: sqlite3.Cursor) -> None:
    # Fetch all tax_rate ids so we can sprinkle adjustments.
    cur.execute("SELECT id, category_id, year FROM tax_rates;")
    rows: List[Tuple[int, int, int]] = cur.fetchall()

    adjustments_to_create = []
    for rate_id, cat_id, yr in rows:
        # Identify whether this tax_rate should receive adjustments.
        # We add NO adjustment for 2002 & 2003 of the target category so that
        # the final value equals the base (simplifies ground-truth).  Add one
        # small adjustment (+0.1) to year 2001 of the target. Many distractors
        # get random adjustments.
        cur.execute("SELECT name FROM categories WHERE id = ?;", (cat_id,))
        cat_name = cur.fetchone()[0]

        if cat_name == "state and local income taxes after federal income tax effects":
            if yr == 2001:
                adjustments_to_create.append((rate_id, "retroactive true-up", 0.1))
            # 2002 & 2003 → no rows (value == base)
        else:
            # 50% chance of 1–3 random adjustments for other categories
            if random.random() < 0.5:
                for _ in range(random.randint(1, 3)):
                    val = round(random.uniform(-1.0, 1.0), 2)
                    adj_type = random.choice(["policy change", "estimate revision", "error correction"])
                    adjustments_to_create.append((rate_id, adj_type, val))

    cur.executemany(
        "INSERT INTO rate_adjustments (rate_id, adj_type, value) VALUES (?, ?, ?);",
        adjustments_to_create,
    )

# ---------------------------------------------------------------------------
# Build DB entry point
# ---------------------------------------------------------------------------

def build_database(db_path: str) -> None:
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        cur = conn.cursor()
        insert_categories(cur)
        populate_tax_rates(cur)
        populate_adjustments(cur)
        conn.commit()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()