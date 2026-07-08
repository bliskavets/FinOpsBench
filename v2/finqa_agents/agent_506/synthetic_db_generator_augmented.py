import argparse
import os
import sqlite3
import random
from typing import List, Tuple

DB_NAME_DEFAULT = "synthetic_finance.db"

# ------------------- schema helpers -------------------

def create_conn(db_path: str) -> sqlite3.Connection:
    return sqlite3.connect(db_path)


def safe_drop(cur: sqlite3.Cursor, table_name: str):
    cur.execute(f"DROP TABLE IF EXISTS {table_name}")


# ------------------- data helpers -------------------

BenefitRow = Tuple[int, int, str, float]  # (id, year, category, amount_million)
ImpactFlagRow = Tuple[int, int]  # (benefit_id, impact_effective_rate)
AuditRow = Tuple[int, str]  # (benefit_id, status)


# Hard-coded deterministic data that guarantees answer traceability
BENEFITS_DATA: List[BenefitRow] = [
    # Year 2008 (noise)
    (1, 2008, "domestic", 50.0),
    (2, 2008, "state", 25.0),
    (3, 2008, "foreign", 35.0),
    # Year 2009 (noise but loosely matches original figures)
    (10, 2009, "domestic", 20.0),
    (11, 2009, "state", 15.0),
    (12, 2009, "foreign", 22.0),
    (13, 2009, "capital", 20.0),
    # ----------------- IMPORTANT: YEAR 2010 -----------------
    # Totals add up to 100 so denominator is 100
    (101, 2010, "domestic", 30.0),
    (102, 2010, "state", 20.0),
    (103, 2010, "foreign", 25.0),
    (104, 2010, "capital", 15.0),   # will NOT impact effective rate
    (105, 2010, "other", 10.0),
    # Year 2011 (noise)
    (201, 2011, "domestic", 40.0),
    (202, 2011, "state", 18.0),
    (203, 2011, "foreign", 30.0),
    (204, 2011, "capital", 17.0),
]

# Flags: 1 == impacts effective rate, 0 == does not
IMPACT_FLAGS: List[ImpactFlagRow] = [
    # 2008 – random split
    (1, 1), (2, 0), (3, 1),
    # 2009 – random split
    (10, 1), (11, 1), (12, 0), (13, 1),
    # 2010 – THIS IS WHAT MATTERS
    # Impact-ful benefits sum => 30 + 20 + 25 + 10 = 85 (matches scenario)
    (101, 1), (102, 1), (103, 1), (104, 0), (105, 1),
    # 2011 – random split
    (201, 1), (202, 0), (203, 1), (204, 0),
]

# Additional "audit" noise table to mislead agents
AUDIT_STATUSES = ["open", "closed", "in-review", "escalated"]
AUDIT_DATA: List[AuditRow] = [(row[0], random.choice(AUDIT_STATUSES)) for row in BENEFITS_DATA]


# ------------------- db initialisation -------------------

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Clean build
    safe_drop(cur, "benefits")
    safe_drop(cur, "benefit_impact_flags")
    safe_drop(cur, "benefit_audit_status")

    # Core table: every unrecognised tax benefit item
    cur.execute(
        """
        CREATE TABLE benefits (
            id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_million REAL NOT NULL
        )
        """
    )

    # Flag table that tells whether a benefit would impact the effective rate if recognised
    cur.execute(
        """
        CREATE TABLE benefit_impact_flags (
            benefit_id INTEGER PRIMARY KEY,
            impact_effective_rate INTEGER NOT NULL CHECK (impact_effective_rate IN (0, 1)),
            FOREIGN KEY (benefit_id) REFERENCES benefits(id)
        )
        """
    )

    # Irrelevant noise table
    cur.execute(
        """
        CREATE TABLE benefit_audit_status (
            benefit_id INTEGER PRIMARY KEY,
            status TEXT NOT NULL,
            FOREIGN KEY (benefit_id) REFERENCES benefits(id)
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executemany(
        "INSERT INTO benefits(id, year, category, amount_million) VALUES(?,?,?,?)",
        BENEFITS_DATA,
    )

    cur.executemany(
        "INSERT INTO benefit_impact_flags(benefit_id, impact_effective_rate) VALUES(?,?)",
        IMPACT_FLAGS,
    )

    cur.executemany(
        "INSERT INTO benefit_audit_status(benefit_id, status) VALUES(?,?)",
        AUDIT_DATA,
    )

    conn.commit()


# ------------------- main entrypoint -------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_NAME_DEFAULT,
        help="Path to the sqlite database that will be generated.",
    )
    args = parser.parse_args()

    # Remove existing file for idempotency
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_conn(args.output)
    try:
        init_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()