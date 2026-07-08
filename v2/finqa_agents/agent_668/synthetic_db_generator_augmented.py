import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator for the unrecognised-tax-benefits
scenario.

To make the environment harder we split the data into multiple related
normalised tables and add a number of distracting rows and columns.  The
monetary information we ultimately need (principal amounts of 2009 federal
and state settlements) now resides two hops away from the identifying
attributes and is mixed with extra component rows (interest, penalty, etc.)
that are irrelevant for the required calculation.

Schema (high-level):
    jurisdictions          – canonical list of jurisdictions (federal/state/…)
    component_types        – principal / interest / penalty …
    settlement_events      – one row per settlement event (year, jurisdiction)
    settlement_amounts     – can hold several component amounts for each event

The answer to the task remains the sum of the **principal** components of the
three 2009 settlement events (299.6 + 62.6 + 5.8 = 367.9 ≈ 368).
"""

def create_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start from scratch for repeatable builds

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE jurisdictions (
            id     INTEGER PRIMARY KEY,
            name   TEXT UNIQUE NOT NULL COLLATE NOCASE
        );

        CREATE TABLE component_types (
            id     INTEGER PRIMARY KEY,
            name   TEXT UNIQUE NOT NULL COLLATE NOCASE
        );

        CREATE TABLE settlement_events (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            jurisdiction_id INTEGER NOT NULL,
            description     TEXT,
            FOREIGN KEY (jurisdiction_id) REFERENCES jurisdictions(id)
        );

        CREATE TABLE settlement_amounts (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            settlement_id      INTEGER NOT NULL,
            component_type_id  INTEGER NOT NULL,
            amount_million     REAL    NOT NULL,
            FOREIGN KEY (settlement_id)     REFERENCES settlement_events(id) ON DELETE CASCADE,
            FOREIGN KEY (component_type_id) REFERENCES component_types(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Reference look-up tables
    # ------------------------------------------------------------------
    jurisdictions = ["federal", "state", "local"]
    cur.executemany("INSERT INTO jurisdictions(name) VALUES (?)", [(j,) for j in jurisdictions])

    component_types = ["principal", "interest", "penalty"]
    cur.executemany("INSERT INTO component_types(name) VALUES (?)", [(c,) for c in component_types])

    # In-memory maps for id resolution
    cur.execute("SELECT id, name FROM jurisdictions")
    juris_map = {name.lower(): jid for jid, name in cur.fetchall()}
    cur.execute("SELECT id, name FROM component_types")
    comp_map = {name.lower(): cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Domain rows (both relevant and distracting)
    # ------------------------------------------------------------------
    events = [
        # year,  jurisdiction,  description
        (2009, "federal", "Risk-management companies dispute (DOJ / IRS)"),
        (2009, "federal", "Captive-insurance premiums accounting method"),
        (2009, "state",   "Aggregate of various state matters"),
        # Distracting rows not needed for the answer
        (2010, "federal", "IRS examination 2005/2007 closure"),
        (2010, "state",   "Various state matters 2010"),
        (2008, "federal", "Some other adjustment 2008"),
    ]

    for year, jurisdiction, desc in events:
        cur.execute(
            "INSERT INTO settlement_events (year, jurisdiction_id, description) VALUES (?,?,?)",
            (year, juris_map[jurisdiction.lower()], desc),
        )
        event_id = cur.lastrowid

        # Determine the principal amount (truthful for core events, arbitrary for fillers)
        if year == 2009 and "Risk" in desc:
            principal = 299.6
        elif year == 2009 and "Captive" in desc:
            principal = 62.6
        elif year == 2009 and "Aggregate" in desc:
            principal = 5.8
        elif year == 2010 and "IRS examination" in desc:
            principal = 1.9
        elif year == 2010 and "Various state" in desc:
            principal = 10.0
        else:
            principal = 50.0  # completely irrelevant filler amount

        # Insert the required principal component
        cur.execute(
            "INSERT INTO settlement_amounts (settlement_id, component_type_id, amount_million) VALUES (?,?,?)",
            (event_id, comp_map["principal"], principal),
        )

        # Add distracting interest and penalty components (5 % and 1 % of principal rounded)
        interest_amt = round(principal * 0.05, 2)
        penalty_amt  = round(principal * 0.01, 2)
        cur.executemany(
            "INSERT INTO settlement_amounts (settlement_id, component_type_id, amount_million) VALUES (?,?,?)",
            [
                (event_id, comp_map["interest"], interest_amt),
                (event_id, comp_map["penalty"],  penalty_amt),
            ],
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
