import argparse
import sqlite3
from pathlib import Path
from datetime import date, timedelta
import random

###############################################################################
#  Augmented synthetic database generator (FIXED)                             #
# ----------------------------------------------------------------------------#
#  The version below corrects the *foreign-key* error that arose when we      #
#  attempted to DROP tables while `PRAGMA foreign_keys = ON`.  In sqlite,     #
#  dropping a *parent* table that is still referenced by a *child* table with #
#  data violates foreign-key constraints.  We resolve this by:                #
#      1.  Temporarily switching FK checks **off** while we clear any prior   #
#          schema.                                                            #
#      2.  Re-enabling FK checks *after* we have re-created the schema.       #
###############################################################################

def create_schema(conn: sqlite3.Connection):
    """Create a richer multi-table schema for the finance litigation domain."""

    conn.executescript(
        """
        /* ----------------------------------------------------------------- */
        /* 1️⃣  Clean slate – disable FK checks & drop tables in any order    */
        /* ----------------------------------------------------------------- */
        PRAGMA foreign_keys = OFF;

        DROP TABLE IF EXISTS royalty_schedule;
        DROP TABLE IF EXISTS settlement_elements;
        DROP TABLE IF EXISTS lawsuits;
        DROP TABLE IF EXISTS settlements;
        DROP TABLE IF EXISTS element_types;
        DROP TABLE IF EXISTS companies;

        /* ----------------------------------------------------------------- */
        /* 2️⃣  Create fresh schema (now we can turn FK checks back on)       */
        /* ----------------------------------------------------------------- */
        PRAGMA foreign_keys = ON;

        /* core reference entities */
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );

        CREATE TABLE settlements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            code            TEXT NOT NULL UNIQUE,         -- short code for joins
            description     TEXT,
            settlement_date DATE
        );

        /* A lawsuit may or may not end with a settlement */
        CREATE TABLE lawsuits (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            plaintiff_id     INTEGER NOT NULL,
            defendant_id     INTEGER NOT NULL,
            description      TEXT,
            filed_date       DATE,
            resolved_date    DATE,
            settlement_id    INTEGER,                     -- nullable (no settlement yet)
            FOREIGN KEY(plaintiff_id)  REFERENCES companies(id),
            FOREIGN KEY(defendant_id) REFERENCES companies(id),
            FOREIGN KEY(settlement_id) REFERENCES settlements(id)
        );

        /* master list of element types (e.g., past damages, license fees, etc.) */
        CREATE TABLE element_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            category    TEXT NOT NULL           -- e.g., monetary / non-monetary
        );

        /* monetary breakdown of each settlement */
        CREATE TABLE settlement_elements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            settlement_id   INTEGER NOT NULL,
            element_type_id INTEGER NOT NULL,
            amount_million  REAL NOT NULL,
            currency        TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY (settlement_id)   REFERENCES settlements(id),
            FOREIGN KEY (element_type_id) REFERENCES element_types(id)
        );

        /* scheduled future royalty payments (noise for the agent) */
        CREATE TABLE royalty_schedule (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            settlement_id   INTEGER NOT NULL,
            period_start    DATE NOT NULL,
            period_end      DATE NOT NULL,
            min_payment_mm  REAL NOT NULL,
            max_payment_mm  REAL NOT NULL,
            region          TEXT,
            FOREIGN KEY (settlement_id) REFERENCES settlements(id)
        );
        """
    )


def _insert_company(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("INSERT OR IGNORE INTO companies(name) VALUES (?)", (name,))
    cur = conn.execute("SELECT id FROM companies WHERE name = ?", (name,))
    return cur.fetchone()[0]


def _insert_element_type(conn: sqlite3.Connection, name: str, category: str = "monetary") -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO element_types(name, category) VALUES (?, ?)", (name, category)
    )
    cur = conn.execute("SELECT id FROM element_types WHERE name = ?", (name,))
    return cur.fetchone()[0]


def populate_data(conn: sqlite3.Connection):
    """Populate the augmented schema with both relevant and distracting data."""
    ###########################################################################
    # 1. Master data                                                           #
    ###########################################################################
    # Companies of interest
    edwards_id   = _insert_company(conn, "Edwards Lifesciences")
    medtronic_id = _insert_company(conn, "Medtronic")

    # Some unrelated companies for noise
    acme_id      = _insert_company(conn, "Acme Pharmaceuticals")
    beta_id      = _insert_company(conn, "BetaCorp Holdings")

    # Element types (both relevant & irrelevant)
    past_damages_id   = _insert_element_type(conn, "past damages")
    license_agree_id  = _insert_element_type(conn, "license agreement")
    covenant_id       = _insert_element_type(conn, "covenant not to sue")
    legal_fees_id     = _insert_element_type(conn, "legal fees")
    consulting_id     = _insert_element_type(conn, "consulting agreement")

    ###########################################################################
    # 2. Settlements (target + decoys)                                         #
    ###########################################################################
    cur = conn.cursor()

    # 2.a  TARGET settlement (Edwards–Medtronic) with the key figures
    cur.execute(
        """INSERT INTO settlements(code, description, settlement_date)
               VALUES(?, ?, ?)""",
        (
            "EDW-MDT-VALVE-2014",
            "Edwards & Medtronic transcatheter valve global settlement",
            "2014-05-01",
        ),
    )
    valve_settlement_id = cur.lastrowid

    # 2.b  Distractor settlement (Acme vs Beta)
    cur.execute(
        """INSERT INTO settlements(code, description, settlement_date)
               VALUES(?, ?, ?)""",
        (
            "ACM-BET-IP-2017",
            "Acme v Beta patent infringement settlement",
            "2017-11-15",
        ),
    )
    acme_settlement_id = cur.lastrowid

    ###########################################################################
    # 3. Link lawsuits → settlements (noise)                                   #
    ###########################################################################
    # Valve lawsuit
    cur.execute(
        """INSERT INTO lawsuits(plaintiff_id, defendant_id, description, filed_date, resolved_date, settlement_id)
               VALUES(?, ?, ?, ?, ?, ?)""",
        (
            edwards_id,
            medtronic_id,
            "Patent dispute regarding transcatheter heart valves",
            "2010-03-12",
            "2014-05-01",
            valve_settlement_id,
        ),
    )
    # Acme lawsuit
    cur.execute(
        """INSERT INTO lawsuits(plaintiff_id, defendant_id, description, filed_date, resolved_date, settlement_id)
               VALUES(?, ?, ?, ?, ?, ?)""",
        (
            acme_id,
            beta_id,
            "Pharma process patent dispute",
            "2015-06-01",
            "2017-11-15",
            acme_settlement_id,
        ),
    )

    ###########################################################################
    # 4. Monetary breakdowns                                                   #
    ###########################################################################
    # 4.a  Elements for TARGET settlement (exact amounts from scenario)
    cur.executemany(
        """INSERT INTO settlement_elements(settlement_id, element_type_id, amount_million, currency)
               VALUES(?,?,?,?)""",
        [
            (valve_settlement_id, past_damages_id,   754.3, "USD"),
            (valve_settlement_id, license_agree_id,  238.0, "USD"),
            (valve_settlement_id, covenant_id,        77.7, "USD"),
            # Noise: include a *non-monetary* entry (amount 0) to distract
            (valve_settlement_id, consulting_id,       0.0, "USD"),
        ],
    )

    # 4.b  Elements for DISTRACTOR settlement
    cur.executemany(
        """INSERT INTO settlement_elements(settlement_id, element_type_id, amount_million, currency)
               VALUES(?,?,?,?)""",
        [
            (acme_settlement_id, past_damages_id,  120.0, "USD"),
            (acme_settlement_id, license_agree_id,  55.0, "USD"),
            (acme_settlement_id, legal_fees_id,      6.5, "USD"),
        ],
    )

    ###########################################################################
    # 5. Royalty schedules (noise only)                                        #
    ###########################################################################
    # Generate quarterly periods 2015-2022 for the valve settlement
    start = date(2015, 1, 1)
    for _ in range(32):  # 8 years * 4 quarters
        end = start + timedelta(days=90)
        cur.execute(
            """INSERT INTO royalty_schedule(settlement_id, period_start, period_end, min_payment_mm, max_payment_mm, region)
                   VALUES(?,?,?,?,?,?)""",
            (
                valve_settlement_id,
                start.isoformat(),
                end.isoformat(),
                40.0,
                60.0,
                random.choice(["United States", "Europe", "APAC"]),
            ),
        )
        start = end

    conn.commit()


def main(output_path: str):
    """Entry-point: build the augmented synthetic database."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the sqlite database will be written.",
    )
    args = parser.parse_args()
    main(args.output)
