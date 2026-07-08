import argparse
import os
import sqlite3
from typing import List, Tuple


################################################################################
# Synthetic Augmented DB Generator                                             #
#                                                                              #
# This script creates an SQLite database that represents Visa's 2008 true-up   #
# but in a substantially more complex schema than the simple version.          #
#                                                                              #
# Tables                                                                      #
# ------                                                                       #
# 1. stock_class        – Registry of all stock classes (id, name, region)     #
# 2. true_up_event      – Corporate events (id, name, date)                    #
# 3. stock_count        – Number of outstanding shares *per class* *per event* #
#                         and *per stage* (pre / post).                        #
#                                                                              #
# Only a subset of rows is actually required to answer the target question,    #
# but many additional, irrelevant rows are inserted to increase the search      #
# space for learning agents.                                                   #
################################################################################

DB_DEFAULT_PATH = "synthetic_finance.db"


# --------------------------------------------------------------------------- #
# Helper functions                                                            #
# --------------------------------------------------------------------------- #

def _executemany(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    """Convenience wrapper around executemany that guarantees idempotency."""
    if rows:
        cur.executemany(stmt, rows)


def _drop_tables(cur: sqlite3.Cursor, tables: List[str]):
    for t in tables:
        cur.execute(f"DROP TABLE IF EXISTS {t}")


# --------------------------------------------------------------------------- #
# Core creation logic                                                         #
# --------------------------------------------------------------------------- #

def create_augmented_database(db_path: str = DB_DEFAULT_PATH):
    """Generate the augmented synthetic finance database."""

    # Ensure the target directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Wipe any pre-existing schema to stay idempotent.
    _drop_tables(
        cur,
        [
            "stock_count",
            "stock_class",
            "true_up_event",
        ],
    )

    # 2. Create schema (with some basic integrity constraints).
    cur.execute(
        """
        CREATE TABLE stock_class (
            class_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            class_name TEXT UNIQUE NOT NULL,
            region     TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE true_up_event (
            event_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            event_name TEXT UNIQUE NOT NULL,
            event_date TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_count (
            count_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id   INTEGER NOT NULL,
            event_id   INTEGER NOT NULL,
            stage      TEXT CHECK(stage IN ('pre', 'post')) NOT NULL,
            shares     INTEGER NOT NULL,
            FOREIGN KEY(class_id)  REFERENCES stock_class(class_id),
            FOREIGN KEY(event_id)  REFERENCES true_up_event(event_id)
        )
        """
    )

    # 3. Populate reference data -------------------------------------------------

    class_rows = [
        ("class usa", "north america"),
        ("class eu (series i)", "europe"),
        ("class eu (series ii)", "europe"),
        ("class eu (series iii)", "europe"),
        ("class canada", "north america"),
        ("class ap", "asia-pacific"),
        ("class lac", "latin america"),
        ("class cemea", "cemea"),
        # Irrelevant noise classes
        ("class xyz", "test region"),
        ("class abc", "test region"),
        ("class phantom", "ghost region"),
    ]

    _executemany(cur, "INSERT INTO stock_class (class_name, region) VALUES (?, ?)", class_rows)

    event_rows = [
        ("visa true-up 2008", "2008-09-30"),
        ("visa ipo 2008", "2008-03-18"),  # unrelated event
        ("dummy audit 2009", "2009-12-31"),  # complete distraction
    ]

    _executemany(cur, "INSERT INTO true_up_event (event_name, event_date) VALUES (?, ?)", event_rows)

    # Helper maps to translate names ➔ IDs --------------------------------------
    cur.execute("SELECT class_id, class_name FROM stock_class")
    class_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT event_id, event_name FROM true_up_event")
    event_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # 4. Insert facts for the *visa true-up 2008* event (the only event that     
    #    matters for the target question)                                        

    true_up_id = event_id_map["visa true-up 2008"]

    true_up_counts = [
        # class_name                stage   shares
        ("class usa",               "pre",  426_390_481),
        ("class usa",               "post", 400_251_872),
        ("class eu (series i)",    "pre",   62_213_201),
        ("class eu (series i)",    "post",  62_213_201),
        ("class eu (series ii)",   "pre",   27_904_464),
        ("class eu (series ii)",   "post",  27_904_464),
        ("class eu (series iii)",  "pre",      549_587),
        ("class eu (series iii)",  "post",     549_587),
        ("class canada",           "pre",   22_034_685),
        ("class canada",           "post",  21_595_528),
        ("class ap",               "pre",  119_100_481),
        ("class ap",               "post", 141_780_635),
        ("class lac",              "pre",   80_137_915),
        ("class lac",              "post",  85_835_549),
        ("class cemea",            "pre",   36_749_698),
        ("class cemea",            "post",  34_949_123),
        # Noise classes with arbitrary numbers
        ("class xyz",              "pre",       1_234),
        ("class xyz",              "post",      1_111),
        ("class abc",              "pre",          987),
        ("class abc",              "post",         654),
    ]

    stock_count_rows = [
        (
            class_id_map[cname],
            true_up_id,
            stage,
            shares,
        )
        for cname, stage, shares in true_up_counts
    ]

    _executemany(
        cur,
        "INSERT INTO stock_count (class_id, event_id, stage, shares) VALUES (?, ?, ?, ?)",
        stock_count_rows,
    )

    # 5. Insert completely irrelevant data for *other* events ------------------
    #    This data is not required for the solution but exists to mislead.

    ipo_id = event_id_map["visa ipo 2008"]
    audit_id = event_id_map["dummy audit 2009"]

    noise_counts = []
    for cname in class_id_map.keys():
        # IPO numbers (made-up)
        noise_counts.append((class_id_map[cname], ipo_id, "pre", 10_000))
        noise_counts.append((class_id_map[cname], ipo_id, "post", 10_000))
        # Audit numbers (made-up)
        noise_counts.append((class_id_map[cname], audit_id, "pre", 20_000))
        noise_counts.append((class_id_map[cname], audit_id, "post", 20_000))

    _executemany(
        cur,
        "INSERT INTO stock_count (class_id, event_id, stage, shares) VALUES (?, ?, ?, ?)",
        noise_counts,
    )

    # 6. Finalise
    conn.commit()
    conn.close()
    print(f"Augmented synthetic database created at: {db_path}")


# --------------------------------------------------------------------------- #
# CLI Entrypoint                                                              #
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic DB for Visa's true-up scenario")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
