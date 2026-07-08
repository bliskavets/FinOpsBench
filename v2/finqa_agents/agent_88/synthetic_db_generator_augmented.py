import argparse
import sqlite3
from pathlib import Path

"""
This augmented database is intentionally more elaborate than the minimal one
created in *synthetic_db_generator.py*.  The goal is to introduce additional
structure (and distraction) while keeping the ground-truth answer — *11 years
currently involved in tax controversies* — unchanged and still derivable.

Schema
------
1. authorities
   • id            INTEGER  primary key
   • name          TEXT
   • jurisdiction  TEXT

2. controversy_cases
   • id            INTEGER  primary key
   • authority_id  INTEGER  → authorities.id
   • title         TEXT                – free-form description of the case
   • status        TEXT                – e.g. "open", "settled", "litigated"

3. controversy_year_ranges
   • id            INTEGER  primary key
   • case_id       INTEGER  → controversy_cases.id
   • start_year    INTEGER            – inclusive
   • end_year      INTEGER            – inclusive
   • is_current    INTEGER (0/1)      – whether the range is *currently*
                                         under controversy

Only the rows whose `is_current = 1` should be considered by downstream
reasoning code.  They encode precisely the three ranges mentioned in the
scenario:
    • 1999–2005   (IRS Appeals Office)
    • 2006–2008   (IRS Field Examination)
    • 2007–2009   (NY State / NY City audits)

Additional *noise* data are inserted as well (old settled cases, completed
examinations, foreign jurisdictions, etc.) so that an agent must filter the
records properly instead of naïvely aggregating everything.
"""

def create_augmented_db(db_path: str):
    # Ensure parent directory exists ------------------------------------------------
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop stray tables from possible earlier runs ----------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS controversy_year_ranges;
        DROP TABLE IF EXISTS controversy_cases;
        DROP TABLE IF EXISTS authorities;
        """
    )

    # -------------------------------------------------------------------------
    # 1. Table: authorities
    # -------------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE authorities (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT    NOT NULL,
            jurisdiction TEXT
        )
        """
    )

    # Insert a few authorities -------------------------------------------------
    authorities = [
        ("IRS", "United States"),
        ("New York State Department of Taxation", "United States"),
        ("New York City Department of Finance", "United States"),
        ("HM Revenue & Customs", "United Kingdom"),
        ("Japan National Tax Agency", "Japan"),
    ]
    cur.executemany("INSERT INTO authorities(name, jurisdiction) VALUES (?, ?)", authorities)

    # Map names to IDs for convenience ----------------------------------------
    cur.execute("SELECT id, name FROM authorities")
    auth_id_map = {name: auth_id for auth_id, name in cur.fetchall()}

    # -------------------------------------------------------------------------
    # 2. Table: controversy_cases
    # -------------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE controversy_cases (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            authority_id INTEGER NOT NULL,
            title        TEXT,
            status       TEXT CHECK(status IN ('open', 'settled', 'litigated', 'closed')),
            FOREIGN KEY (authority_id) REFERENCES authorities(id)
        )
        """
    )

    cases = [
        # Current, OPEN cases that matter for the task ------------------------
        (auth_id_map["IRS"], "IRS Appeals Office – Remaining Issues", "open"),
        (auth_id_map["IRS"], "IRS Field Examination – Various Years", "open"),
        (auth_id_map["New York State Department of Taxation"], "NY State Audit", "open"),
        (auth_id_map["New York City Department of Finance"], "NY City Audit", "open"),

        # Noise: historical or foreign cases ----------------------------------
        (auth_id_map["HM Revenue & Customs"], "UK Audit – Resolved", "settled"),
        (auth_id_map["Japan National Tax Agency"], "Japan Examination 2010–2012", "closed"),
    ]
    cur.executemany("INSERT INTO controversy_cases(authority_id, title, status) VALUES (?, ?, ?)", cases)

    # Retrieve case IDs to use below -----------------------------------------
    cur.execute("SELECT id, title FROM controversy_cases")
    case_id_map = {title: cid for cid, title in cur.fetchall()}

    # -------------------------------------------------------------------------
    # 3. Table: controversy_year_ranges
    # -------------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE controversy_year_ranges (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id    INTEGER NOT NULL,
            start_year INTEGER NOT NULL,
            end_year   INTEGER NOT NULL,
            is_current INTEGER NOT NULL CHECK(is_current IN (0,1)),
            FOREIGN KEY (case_id) REFERENCES controversy_cases(id)
        )
        """
    )

    # Insert year-ranges ------------------------------------------------------
    ranges = [
        # ---------------- Relevant OPEN ranges ------------------------------
        (case_id_map["IRS Appeals Office – Remaining Issues"], 1999, 2005, 1),
        (case_id_map["IRS Field Examination – Various Years"], 2006, 2008, 1),
        # The NY State audit and NY City audit *share* the same multi-year
        # controversy period 2007–2009 (two separate authorities).
        (case_id_map["NY State Audit"], 2007, 2009, 1),
        (case_id_map["NY City Audit"], 2007, 2009, 1),

        # ---------------- Irrelevant / resolved ranges -----------------------
        (case_id_map["HM Revenue & Customs – Resolved" if False else list(case_id_map.keys())[4]], 2000, 2010, 0),
        (case_id_map["Japan Examination 2010–2012"], 2010, 2012, 0),
    ]
    cur.executemany(
        "INSERT INTO controversy_year_ranges(case_id, start_year, end_year, is_current) VALUES (?, ?, ?, ?)",
        ranges,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the SQLite database.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
