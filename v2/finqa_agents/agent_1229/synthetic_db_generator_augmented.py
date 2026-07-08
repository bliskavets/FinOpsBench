import argparse
import sqlite3
import random
from datetime import datetime
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Category master-data
# ---------------------------------------------------------------------------
CORE_CATEGORIES: List[Tuple[int, str, str]] = [
    (1, "route", "Route miles – length of the network (no double counting)"),
    (2, "other main line", "Secondary main lines maintained by the railroad"),
    (3, "passing lines and turnouts", "Smaller side tracks allowing passing"),
    (4, "switching and classification yard lines", "Tracks inside switching yards"),
]

DISTRACTOR_CATEGORIES: List[Tuple[int, str, str]] = [
    (5, "industrial leads", "Dead-end tracks serving industrial customers"),
    (6, "yard leads", "Short tracks connecting yards with the main network"),
]

ALL_CATEGORIES: List[Tuple[int, str, str]] = CORE_CATEGORIES + DISTRACTOR_CATEGORIES

# ---------------------------------------------------------------------------
# Hard-coded mileages that must stay faithful to the disclosure.
# ---------------------------------------------------------------------------
CRITICAL_TRACK_MILES = {
    2013: {
        "route": 31838,
        "other main line": 6766,
        "passing lines and turnouts": 3167,
        "switching and classification yard lines": 9090,
    }
}

EXTRA_YEARS = [2011, 2012, 2014, 2015]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _random_miles(base: int, variation_pct: float = 0.05) -> int:
    """Return *base* randomly jittered by ±variation_pct.«"""  # noqa: D401
    delta = int(base * variation_pct)
    return base + random.randint(-delta, delta)


def _generate_synthetic_yearly_data() -> List[Tuple[int, int, int]]:
    """Build (year, category_id, miles) rows for every year & category."""
    rows: List[Tuple[int, int, int]] = []

    # -- 2013 exact disclosure ------------------------------------------------
    for cat_id, cat_name, _ in CORE_CATEGORIES:
        miles = CRITICAL_TRACK_MILES[2013][cat_name]
        rows.append((2013, cat_id, miles))

    # Distractor categories for 2013 (they exist but are 0 miles)
    for cat_id, _, _ in DISTRACTOR_CATEGORIES:
        rows.append((2013, cat_id, 0))

    # -- Synthetic extra years -----------------------------------------------
    random.seed(42)
    for year in EXTRA_YEARS:
        base_route = 32000 if year >= 2014 else 31800
        for cat_id, cat_name, _ in ALL_CATEGORIES:
            if cat_name == "route":
                miles = _random_miles(base_route)
            elif cat_name == "other main line":
                miles = _random_miles(6700)
            elif cat_name == "passing lines and turnouts":
                miles = _random_miles(3100)
            elif cat_name == "switching and classification yard lines":
                miles = _random_miles(9000)
            else:  # Distractors
                miles = _random_miles(1500)
            rows.append((year, cat_id, miles))

    return rows

# ---------------------------------------------------------------------------
# Schema generation
# ---------------------------------------------------------------------------

def _drop_legacy_tables(cur: sqlite3.Cursor):
    """If a *legacy* simple schema already exists (from the non-augmented DB
    generator), get rid of it so we can create our richer schema.
    """
    # Older version had a `track_miles` table with **category TEXT** column.
    # Attempting to insert into `category_id` crashes.  Wipe & recreate.
    cur.execute("DROP TABLE IF EXISTS track_miles;")
    cur.execute("DROP TABLE IF EXISTS categories;")
    cur.execute("DROP TABLE IF EXISTS employee_stats;")


def create_augmented_db(path: str) -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Clean slate so that running the script multiple times is deterministic.
    _drop_legacy_tables(cur)

    # ---------------------------------------------------------------------
    # Core tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE categories (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE track_miles (
            year        INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            miles       INTEGER NOT NULL,
            PRIMARY KEY (year, category_id),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
        """
    )

    # Extra unrelated table for noise
    cur.execute(
        """
        CREATE TABLE employee_stats (
            year                  INTEGER PRIMARY KEY,
            headquarters_employees INTEGER,
            field_employees        INTEGER,
            updated_at             TEXT
        )
        """
    )

    # ---------------------------------------------------------------------
    # Populate reference & fact tables
    # ---------------------------------------------------------------------

    cur.executemany(
        "INSERT INTO categories (id, name, description) VALUES (?, ?, ?)",
        ALL_CATEGORIES,
    )

    yearly_rows = _generate_synthetic_yearly_data()
    cur.executemany(
        "INSERT INTO track_miles (year, category_id, miles) VALUES (?, ?, ?)",
        yearly_rows,
    )

    now_iso = datetime.utcnow().isoformat()
    employee_rows = [
        (yr, random.randint(3500, 4500), random.randint(20000, 30000), now_iso)
        for yr in [2011, 2012, 2013, 2014, 2015]
    ]
    cur.executemany(
        "INSERT INTO employee_stats VALUES (?, ?, ?, ?)", employee_rows
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Create an *augmented* synthetic DB for the railroad-miles scenario.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be created/overwritten",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic DB successfully created at '{args.output}'.")


if __name__ == "__main__":
    main()
