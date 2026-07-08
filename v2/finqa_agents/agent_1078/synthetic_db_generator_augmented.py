import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator intentionally produces a **richer / noisier** schema than the
minimal database from step-2 in order to make the reasoning path for an agent longer.
It still contains all the data necessary to obtain the correct answer to the sample
question, but it also adds several distracting tables and rows.

Schema overview
---------------
1. entity_types
        id              INTEGER  PK
        name            TEXT     UNIQUE

2. reports
        id              INTEGER  PK
        report_date     TEXT     (YYYY-MM-DD) UNIQUE
        description     TEXT

3. commercial_paper
        id              INTEGER  PK
        report_id       INTEGER  FK -> reports(id)
        entity_type_id  INTEGER  FK -> entity_types(id)
        amount_billion  REAL     -- numeric figure in billions of USD

4. short_term_borrowings   (irrelevant noise for the target task)
        id              INTEGER  PK
        report_id       INTEGER  FK -> reports(id)
        entity_type_id  INTEGER  FK -> entity_types(id)
        borrowing_type  TEXT     -- e.g. "repo", "broker borrowing" …
        amount_billion  REAL

5. fx_swaps   (completely irrelevant)
        id              INTEGER  PK
        report_id       INTEGER  FK -> reports(id)
        notional_usd_bn REAL
        tenor_days      INTEGER

Only table (3) *commercial_paper* is required to answer the question, but all other
tables are added to obscure the solution space.
"""

# Hard-coded figures for 2010-12-31 (these drive the final answer)
CP_BANK_2010 = 15.0
CP_NONBANK_2010 = 9.7
CP_TOTAL_2010 = 24.7  # equal to BANK + NONBANK in our synthetic world

# Some extra random numbers for other years / entities (deterministic via seed)
RNG = random.Random(42)

YEARS = ["2009-12-31", "2010-12-31", "2011-12-31"]
ENTITY_NAMES = ["bank", "non-bank", "broker-dealer", "insurance", "total_citigroup"]
BORROWING_TYPES = ["repo", "broker borrowing", "FHLB advance", "CD"]


def build_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any existing objects (makes the script idempotent)
    cur.executescript(
        """
        DROP TABLE IF EXISTS fx_swaps;
        DROP TABLE IF EXISTS short_term_borrowings;
        DROP TABLE IF EXISTS commercial_paper;
        DROP TABLE IF EXISTS reports;
        DROP TABLE IF EXISTS entity_types;
        """
    )

    # 1) entity_types
    cur.execute(
        """
        CREATE TABLE entity_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    # 2) reports
    cur.execute(
        """
        CREATE TABLE reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT UNIQUE NOT NULL,
            description TEXT
        )
        """
    )

    # 3) commercial_paper
    cur.execute(
        """
        CREATE TABLE commercial_paper (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            entity_type_id INTEGER NOT NULL,
            amount_billion REAL NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id),
            FOREIGN KEY (entity_type_id) REFERENCES entity_types(id)
        )
        """
    )

    # 4) short_term_borrowings – distraction
    cur.execute(
        """
        CREATE TABLE short_term_borrowings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            entity_type_id INTEGER NOT NULL,
            borrowing_type TEXT NOT NULL,
            amount_billion REAL NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id),
            FOREIGN KEY (entity_type_id) REFERENCES entity_types(id)
        )
        """
    )

    # 5) fx_swaps – complete noise
    cur.execute(
        """
        CREATE TABLE fx_swaps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            notional_usd_bn REAL NOT NULL,
            tenor_days INTEGER NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id)
        )
        """
    )

    # Insert entity types
    cur.executemany(
        "INSERT INTO entity_types (name) VALUES (?)",
        [(name,) for name in ENTITY_NAMES],
    )

    # Insert reports
    cur.executemany(
        "INSERT INTO reports (report_date, description) VALUES (?, ?)",
        [(date, f"Year-end report {date[:4]}") for date in YEARS],
    )

    # Helper maps
    cur.execute("SELECT id, name FROM entity_types")
    ent_map = {name: eid for eid, name in cur.fetchall()}

    cur.execute("SELECT id, report_date FROM reports")
    rep_map = {date: rid for rid, date in cur.fetchall()}

    # Insert commercial paper rows – deterministic but noisy
    cp_rows = []
    for date in YEARS:
        for ent in ENTITY_NAMES:
            if date == "2010-12-31":
                # Hard-coded truthful figures for the crucial entities
                if ent == "bank":
                    amt = CP_BANK_2010
                elif ent == "non-bank":
                    amt = CP_NONBANK_2010
                elif ent == "total_citigroup":
                    amt = CP_TOTAL_2010
                else:  # other entities get random small numbers
                    amt = round(RNG.uniform(0.5, 3.0), 1)
            else:
                # Random-ish numbers for other years
                base = 12 if ent == "bank" else 8 if ent == "non-bank" else 20
                jitter = RNG.uniform(-3, 3)
                amt = round(max(1.0, base + jitter), 1)
            cp_rows.append((rep_map[date], ent_map[ent], amt))

    cur.executemany(
        "INSERT INTO commercial_paper (report_id, entity_type_id, amount_billion) VALUES (?, ?, ?)",
        cp_rows,
    )

    # Insert short_term_borrowings rows – pure noise
    stb_rows = []
    for date in YEARS:
        for ent in ["bank", "non-bank", "broker-dealer"]:
            for btype in BORROWING_TYPES:
                amt = round(RNG.uniform(1, 25), 1)
                stb_rows.append((rep_map[date], ent_map[ent], btype, amt))
    cur.executemany(
        "INSERT INTO short_term_borrowings (report_id, entity_type_id, borrowing_type, amount_billion)"
        " VALUES (?, ?, ?, ?)",
        stb_rows,
    )

    # Insert fx_swaps noise
    fx_rows = []
    for date in YEARS:
        for _ in range(5):
            notional = round(RNG.uniform(10, 150), 1)
            tenor = RNG.choice([7, 14, 30, 90])
            fx_rows.append((rep_map[date], notional, tenor))
    cur.executemany(
        "INSERT INTO fx_swaps (report_id, notional_usd_bn, tenor_days) VALUES (?, ?, ?)",
        fx_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB with extra noise.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
