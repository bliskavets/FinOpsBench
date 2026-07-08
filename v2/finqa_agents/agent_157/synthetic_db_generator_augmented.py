import argparse
import os
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------

Creates a *richer* SQLite database than the minimal version so that the
reasoning path to the correct answer becomes longer and therefore harder for
an LLM-powered agent.

Schema (high-level):

1. unit_class
   • id  – primary key
   • unit_type – text label e.g. "preferred a units"
   • par_value_per_unit – real (USD thousands) – **noise for this task**
   • category – e.g. "preferred", "downreit", "convertible"
   • issuance_year – integer – **noise**

2. redemption_method
   • id – primary key
   • method_desc – text such as "cash", "cash/charitable contribution"

3. redemption_event
   • id – primary key
   • unit_class_id – FK → unit_class.id
   • redemption_date – ISO date string (YYYY-MM-DD)
   • units_redeemed – integer
   • par_value_redeemed_millions – real
   • redemption_method_id – FK → redemption_method.id

Data strategy:
   • We insert *multiple* redemption events for several unit classes so that
     the agent must inspect the correct one (the 2010 event for "preferred a
     units" that carries a par value of **4.8** million).
   • Extra, irrelevant unit classes and redemption events are added as
     distractors.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Static data used to populate the augmented database
# ---------------------------------------------------------------------------

UNIT_CLASSES = [
    # (unit_type, par_value_per_unit_k, category, issuance_year)
    ("preferred a units", 1.0, "preferred", 2005),
    ("preferred b units", 1.0, "preferred", 2005),
    ("class a preferred units", 10.0, "preferred", 2000),
    ("class b-1 preferred units", 10.0, "preferred", 2000),
    ("class b-2 preferred units", 10.0, "preferred", 2000),
    ("class c downreit units", 30.52, "downreit", 2004),
    ("convertible units", 37.24, "convertible", 2006),
    # Noise / distractor
    ("series d special units", 5.0, "special", 2003),
]

REDEMPTION_METHODS = [
    ("cash",),
    ("cash/charitable contribution",),
    ("stock swap",),  # noisy method never used for the answer
]

# Helper dict will be built at runtime to map description → PK id.

REDEMPTION_EVENTS = [
    # Each tuple:
    # (unit_type  ↩ FK by name, redemption_date, units_redeemed,
    #  par_value_redeemed_millions, redemption_method_desc)

    # ---------------------- TARGET UNIT CLASS -----------------------------
    ("preferred a units", "2009-12-31", 1_000_000, 2.0, "cash"),  # distractor
    ("preferred a units", "2010-12-31", 2_200_000, 4.8, "cash"),  # *** answer ***

    # ---------------------- OTHER PREFERRED CLASSES -----------------------
    ("class a preferred units", "2010-12-31", 2_000, 20.0, "cash"),
    ("class b-1 preferred units", "2010-12-31", 2_438, 24.4, "cash"),
    ("class b-2 preferred units", "2010-12-31", 5_576, 55.8, "cash/charitable contribution"),

    # ---------------------- DOWNREIT & CONVERTIBLE ------------------------
    ("class c downreit units", "2010-12-31", 61_804, 1.9, "cash"),
    ("convertible units", "2011-01-05", 138_015, 5.3, "stock swap"),

    # ---------------------- NOISE / EXTRA EVENTS --------------------------
    ("preferred b units", "2011-12-31", 500_000, 1.1, "cash"),
    ("series d special units", "2008-06-30", 10_000, 0.7, "cash"),
]

# ---------------------------------------------------------------------------
# Database build helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS unit_class (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_type       TEXT NOT NULL UNIQUE,
            par_value_per_unit_k REAL,
            category        TEXT,
            issuance_year   INTEGER
        );

        CREATE TABLE IF NOT EXISTS redemption_method (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            method_desc TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS redemption_event (
            id                          INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_class_id               INTEGER NOT NULL,
            redemption_date             TEXT NOT NULL,  -- ISO YYYY-MM-DD
            units_redeemed              INTEGER NOT NULL,
            par_value_redeemed_millions REAL NOT NULL,
            redemption_method_id        INTEGER NOT NULL,
            FOREIGN KEY(unit_class_id)    REFERENCES unit_class(id),
            FOREIGN KEY(redemption_method_id) REFERENCES redemption_method(id)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Insert unit classes
    cur.executemany(
        """
        INSERT INTO unit_class (
            unit_type, par_value_per_unit_k, category, issuance_year
        ) VALUES (?,?,?,?);
        """,
        UNIT_CLASSES,
    )

    # 2. Insert redemption methods and keep mapping
    cur.executemany(
        "INSERT INTO redemption_method (method_desc) VALUES (?);",
        REDEMPTION_METHODS,
    )

    # Build mapping dicts
    cur.execute("SELECT id, unit_type FROM unit_class;")
    unit_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, method_desc FROM redemption_method;")
    method_map = {row[1]: row[0] for row in cur.fetchall()}

    # 3. Insert redemption events translating FK text → id
    rows_to_insert = []
    for unit_type, r_date, units, par_val_mn, method_desc in REDEMPTION_EVENTS:
        unit_id = unit_map[unit_type]
        method_id = method_map[method_desc]
        rows_to_insert.append((unit_id, r_date, units, par_val_mn, method_id))

    cur.executemany(
        """
        INSERT INTO redemption_event (
            unit_class_id, redemption_date, units_redeemed,
            par_value_redeemed_millions, redemption_method_id
        ) VALUES (?,?,?,?,?);
        """,
        rows_to_insert,
    )

    conn.commit()


def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
