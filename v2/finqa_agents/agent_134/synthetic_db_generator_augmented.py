import argparse
import sqlite3
from typing import Dict


###############################################################################
# Synthetic Finance DB (Augmented version)
###############################################################################
#  ┌──────────┐      ┌───────────────────┐      ┌───────────────┐
#  │ issuers  │───┬──│ security_issuances│───┬──│    notes      │
#  └──────────┘   │  └───────────────────┘   │  └───────────────┘
#                 │                          │
#                 └──────────────────────────┘
#  Additional helper table: currencies (for noise & extensibility)
#
#  The relevant path for the Kilimanjaro-question is:
#      issuers.name = "Kilimanjaro"  →  their security_issuances between
#      2014-01-01 and 2017-12-31  →  related rows in notes  →  sum(face_value_thousand).
#
#  Extra rows / tables are injected to create realistic "distractors" that
#  make the reasoning task harder for an autonomous agent.
###############################################################################

def _create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented database."""

    cur.executescript(
        """
        DROP TABLE IF EXISTS notes;
        DROP TABLE IF EXISTS security_issuances;
        DROP TABLE IF EXISTS issuers;
        DROP TABLE IF EXISTS currencies;

        CREATE TABLE issuers (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL
        );

        CREATE TABLE security_issuances (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            issuer_id     INTEGER NOT NULL,
            issue_date    TEXT    NOT NULL,      -- ISO date string
            description   TEXT,
            FOREIGN KEY (issuer_id) REFERENCES issuers(id)
        );

        CREATE TABLE notes (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            issuance_id          INTEGER NOT NULL,
            series_code          TEXT,
            face_value_thousand  INTEGER NOT NULL,   -- amount × 1,000 USD equivalent
            currency_code        TEXT NOT NULL,
            FOREIGN KEY (issuance_id)  REFERENCES security_issuances(id)
        );

        CREATE TABLE currencies (
            code        TEXT PRIMARY KEY,
            description TEXT,
            usd_rate    REAL        --  1 unit of currency in USD (for noise only)
        );
        """
    )


def _insert_reference_data(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Populate issuers & currencies and return a map issuer_name → issuer_id."""

    issuers = ["Kilimanjaro", "MonteRosa", "Everest Capital"]
    cur.executemany("INSERT INTO issuers (name) VALUES (?)", [(n,) for n in issuers])

    currencies = [
        ("USD", "United States Dollar", 1.0),
        ("EUR", "Euro", 1.12),
        ("GBP", "British Pound", 1.28),
    ]
    cur.executemany("INSERT INTO currencies (code, description, usd_rate) VALUES (?,?,?)", currencies)

    # Map name → id for convenience
    cur.execute("SELECT id, name FROM issuers")
    return {row[1]: row[0] for row in cur.fetchall()}


def _populate_issuances_and_notes(cur: sqlite3.Cursor, issuer_map: Dict[str, int]):
    """Insert both the target data *and* distracting data."""

    # Helper to insert issuance & return its id
    def add_issuance(issuer_name: str, date: str, desc: str):
        cur.execute(
            "INSERT INTO security_issuances (issuer_id, issue_date, description) "
            "VALUES (?,?,?)",
            (issuer_map[issuer_name], date, desc),
        )
        return cur.lastrowid

    # ------------------------------------------------------------------
    # TRUE kilimanjaro issuances relevant for the answer
    # ------------------------------------------------------------------
    true_kili_data = [
        ("2014-04-24", "Series 2014-1", 450000),
        ("2014-11-18", "Series 2014-2", 500000),
        ("2015-12-01", "Series 2015-1", 625000),
        ("2017-04-13", "Series 2017-1", 950000),
        ("2017-04-13", "Series 2017-2", 300000),
    ]

    for issue_date, series_code, amount in true_kili_data:
        iss_id = add_issuance("Kilimanjaro", issue_date, f"{series_code} issued on {issue_date}")
        cur.execute(
            "INSERT INTO notes (issuance_id, series_code, face_value_thousand, currency_code) "
            "VALUES (?,?,?,?)",
            (iss_id, series_code, amount, "USD"),
        )

    # ------------------------------------------------------------------
    # Additional Kilimanjaro issuances that are OUTSIDE the target window
    # ------------------------------------------------------------------
    distract_kili = [
        ("2013-01-15", "Series 2013-1", 200000),
        ("2018-05-10", "Series 2018-1", 380000),
    ]
    for issue_date, series_code, amount in distract_kili:
        iss_id = add_issuance("Kilimanjaro", issue_date, f"{series_code} (distractor)")
        # Purposefully use a non-USD currency for additional noise
        cur.execute(
            "INSERT INTO notes (issuance_id, series_code, face_value_thousand, currency_code) "
            "VALUES (?,?,?,?)",
            (iss_id, series_code, amount, "EUR"),
        )

    # ------------------------------------------------------------------
    # Issuances for OTHER issuers (pure distraction)
    # ------------------------------------------------------------------
    other_issuances = [
        ("MonteRosa", "2015-07-21", "MR-2015-A", 150000, "USD"),
        ("MonteRosa", "2016-09-14", "MR-2016-B", 275000, "GBP"),
        ("Everest Capital", "2017-11-30", "EC-2017-X", 500000, "USD"),
    ]
    for issuer, date, series, amt, cc in other_issuances:
        iss_id = add_issuance(issuer, date, f"{series} ({issuer})")
        cur.execute(
            "INSERT INTO notes (issuance_id, series_code, face_value_thousand, currency_code) "
            "VALUES (?,?,?,?)",
            (iss_id, series, amt, cc),
        )


###############################################################################
# Public facing function
###############################################################################

def create_augmented_database(db_path: str = "synthetic_finance.db"):
    """Generate the augmented SQLite database containing several tables with
    both relevant and irrelevant data points.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)

    issuer_map = _insert_reference_data(cur)
    _populate_issuances_and_notes(cur, issuer_map)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create augmented synthetic finance DB.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created.")
    args = parser.parse_args()

    create_augmented_database(args.output)
