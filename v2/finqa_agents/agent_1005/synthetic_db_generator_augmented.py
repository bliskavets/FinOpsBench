import argparse
import sqlite3
import os
from typing import Dict, List, Tuple

"""
This augmented database generator makes the schema noticeably more complex
than the minimal one used in the earlier steps.  It introduces normalised
reference tables (lessees, generating_units, lease_contracts) and splits the
payment disclosure into two granular tables – one for the *minimum lease
payments* schedule and another for *interest components*.  In addition, it
injects several irrelevant lessees / units / contracts so that a naïve agent
will have to navigate through distractors.

Even though the schema is richer, the critical facts that allow the question
("what portion of the total future minimum lease payments for Entergy
Louisiana is due within the next 12 months?") to be answered remain present.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

###############################################################################
# Helper data for the Waterford-3 contract (truthful rows)                    #
###############################################################################

authentic_payment_schedule: Dict[str, int] = {
    "2004": 31739,
    "2005": 14554,
    "2006": 18262,
    "2007": 18754,
    "2008": 22606,
    "years_thereafter": 366514,
    "total": 472429,
}

authentic_interest_components: Dict[str, int] = {
    "2004": 14000,  # fabricated but consistent numbers – not needed for answer
    "2005": 12000,
    "2006": 11000,
    "2007": 10000,
    "2008": 9000,
    "years_thereafter": 145895,
    "total": 209895,
}

###############################################################################
# Utility functions                                                           #
###############################################################################

def executemany(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    """Small wrapper so we do not forget to convert to list."""
    cur.executemany(stmt, rows)

###############################################################################
# Main creation routine                                                       #
###############################################################################

def create_augmented_database(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Drop existing schema (if any) for idempotency                         
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS interest_schedule;
        DROP TABLE IF EXISTS payment_schedule;
        DROP TABLE IF EXISTS lease_contracts;
        DROP TABLE IF EXISTS generating_units;
        DROP TABLE IF EXISTS lessees;
        """
    )

    # ---------------------------------------------------------------------
    # Create reference tables                                               
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE lessees (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE generating_units (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            lessee_id INTEGER NOT NULL,
            name      TEXT NOT NULL,
            FOREIGN KEY (lessee_id) REFERENCES lessees(id)
        );

        CREATE TABLE lease_contracts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id      INTEGER NOT NULL,
            contract_ref TEXT NOT NULL,
            start_year   INTEGER NOT NULL,
            term_years   INTEGER NOT NULL,
            implicit_rate REAL,
            FOREIGN KEY (unit_id) REFERENCES generating_units(id)
        );

        -- Minimum lease payment schedule (amounts in thousands)
        CREATE TABLE payment_schedule (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id    INTEGER NOT NULL,
            payment_year   TEXT NOT NULL,  -- '2004', 'years_thereafter', 'total', etc.
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (contract_id) REFERENCES lease_contracts(id)
        );

        -- Interest component schedule (noise – not required for the task)
        CREATE TABLE interest_schedule (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id    INTEGER NOT NULL,
            payment_year   TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (contract_id) REFERENCES lease_contracts(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert the "real" lessee / unit / contract (Entergy Louisiana / Waterford-3)
    # ---------------------------------------------------------------------
    cur.execute("INSERT INTO lessees (name) VALUES (?)", ("Entergy Louisiana",))
    entergy_louisiana_id = cur.lastrowid

    cur.execute(
        "INSERT INTO generating_units (lessee_id, name) VALUES (?, ?)",
        (entergy_louisiana_id, "Waterford 3"),
    )
    waterford_3_unit_id = cur.lastrowid

    cur.execute(
        """
        INSERT INTO lease_contracts (unit_id, contract_ref, start_year, term_years, implicit_rate)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            waterford_3_unit_id,
            "WF3-SLB-1989",  # synthetic contract reference
            1989,
            28,
            7.45,
        ),
    )
    waterford_3_contract_id = cur.lastrowid

    # Minimum payment schedule rows
    executemany(
        cur,
        "INSERT INTO payment_schedule (contract_id, payment_year, amount_thousands) VALUES (?, ?, ?)",
        [
            (waterford_3_contract_id, yr, amt)
            for yr, amt in authentic_payment_schedule.items()
        ],
    )

    # Interest schedule rows (noise)
    executemany(
        cur,
        "INSERT INTO interest_schedule (contract_id, payment_year, amount_thousands) VALUES (?, ?, ?)",
        [
            (waterford_3_contract_id, yr, amt)
            for yr, amt in authentic_interest_components.items()
        ],
    )

    # ---------------------------------------------------------------------
    # Inject distracting lessees / units / contracts with random data       
    # ---------------------------------------------------------------------
    dummy_lessees = [
        "Entergy Arkansas",
        "XYZ Industries",
        "Global Manufacturing Corp",
    ]

    for lessee_name in dummy_lessees:
        cur.execute("INSERT INTO lessees (name) VALUES (?)", (lessee_name,))
        lessee_id = cur.lastrowid

        # Each dummy lessee can have 1-2 units
        for idx in range(1, 3):
            unit_name = f"Unit-{idx}"
            cur.execute(
                "INSERT INTO generating_units (lessee_id, name) VALUES (?, ?)",
                (lessee_id, unit_name),
            )
            unit_id = cur.lastrowid

            # Create a contract
            cur.execute(
                """
                INSERT INTO lease_contracts (unit_id, contract_ref, start_year, term_years, implicit_rate)
                VALUES (?, ?, ?, ?, ?)
                """,
                (unit_id, f"CNT-{lessee_name[:3]}-{idx}", 2000 + idx, 25, 6.5 + idx),
            )
            contract_id = cur.lastrowid

            # Generate synthetic schedule data for the dummy contract
            years = ["2004", "2005", "2006", "2007", "2008", "years_thereafter", "total"]
            base = 10000 * idx  # just to have different magnitudes
            schedule_values = {
                yr: base + (i * 500) for i, yr in enumerate(years[:-1])  # yearly buckets
            }
            schedule_values["years_thereafter"] = base * 20
            schedule_values["total"] = sum(schedule_values.values())

            executemany(
                cur,
                "INSERT INTO payment_schedule (contract_id, payment_year, amount_thousands) VALUES (?, ?, ?)",
                [(contract_id, yr, amt) for yr, amt in schedule_values.items()],
            )

            # Corresponding (dummy) interest schedule rows
            executemany(
                cur,
                "INSERT INTO interest_schedule (contract_id, payment_year, amount_thousands) VALUES (?, ?, ?)",
                [
                    (contract_id, yr, int(amt * 0.4)) for yr, amt in schedule_values.items()
                ],
            )

    # ---------------------------------------------------------------------
    conn.commit()
    conn.close()

###############################################################################
# Entry-point                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
