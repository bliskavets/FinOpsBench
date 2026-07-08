import argparse
import sqlite3
from pathlib import Path


# -----------------------------------------------------------------------------
# Synthetic *augmented* database generator
# -----------------------------------------------------------------------------
# Compared with the minimal DB, the augmented version normalises the schema into
# multiple tables (issuers, instruments, issuances) and purposefully injects
# additional, irrelevant records so that an agent must:  
#   • join across tables, and  
#   • filter both by issuer AND by instrument type AND by year.  
# This makes short-cut strategies ("just sum everything in 2014/15") fail.
# -----------------------------------------------------------------------------

def create_db(path: str):
    """Create an augmented SQLite database that models a broader set of capital
    market transactions, not only the ones relevant to the question.

    The target answer (1 575 000) is still recoverable but now requires the
    agent to: (1) locate Kilimanjaro's `issuer_id`, (2) locate the `instrument_id`
    for *notes*, and (3) filter issuances by both IDs and year.
    """

    db_file = Path(path)
    if db_file.exists():
        db_file.unlink()  # ensure idempotency

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Enable foreign keys (off by default in SQLite).
    # ------------------------------------------------------------------
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Schema creation
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS issuances;
        DROP TABLE IF EXISTS instruments;
        DROP TABLE IF EXISTS issuers;

        CREATE TABLE issuers (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE,
            domicile TEXT
        );

        CREATE TABLE instruments (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_type TEXT NOT NULL,   -- e.g. 'notes', 'reinsurance', ...
            description     TEXT
        );

        CREATE TABLE issuances (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            issuer_id       INTEGER NOT NULL REFERENCES issuers(id) ON DELETE CASCADE,
            instrument_id   INTEGER NOT NULL REFERENCES instruments(id) ON DELETE CASCADE,
            issue_date      TEXT NOT NULL,   -- ISO YYYY-MM-DD
            amount_thousand INTEGER NOT NULL,
            currency        TEXT DEFAULT 'USD',
            series_name     TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    issuers = [
        ("Kilimanjaro Re Ltd.", "BMU"),
        ("Everest Re Ltd.", "BMU"),
        ("Pineapple Capital Trust", "USA"),
    ]
    cur.executemany("INSERT INTO issuers (name, domicile) VALUES (?, ?);", issuers)

    instruments = [
        ("notes", "Senior or secured catastrophe-linked notes"),
        ("reinsurance", "Collateralised reinsurance contracts"),
        ("subordinated debt", "Junior subordinated debentures"),
        ("preferred shares", "Perpetual non-cumulative preference shares"),
    ]
    cur.executemany("INSERT INTO instruments (instrument_type, description) VALUES (?, ?);", instruments)

    # Helper dictionaries for FK look-ups
    cur.execute("SELECT id, name FROM issuers;")
    issuer_id_map = {name: _id for _id, name in cur.fetchall()}

    cur.execute("SELECT id, instrument_type FROM instruments;")
    instr_id_map = {t: _id for _id, t in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate fact table with *both relevant and irrelevant* records.
    # ------------------------------------------------------------------
    issuances = [
        # ————— Relevant three note issuances (answer depends on these) —————
        (issuer_id_map["Kilimanjaro Re Ltd."], instr_id_map["notes"], "2014-04-24", 450_000, "USD", "Series 2014-1"),
        (issuer_id_map["Kilimanjaro Re Ltd."], instr_id_map["notes"], "2014-11-18", 500_000, "USD", "Series 2014-2"),
        (issuer_id_map["Kilimanjaro Re Ltd."], instr_id_map["notes"], "2015-12-01", 625_000, "USD", "Series 2015-1"),

        # ————— Noise / traps —————
        # Kilimanjaro reinsurance contracts (should be ignored because instrument ≠ notes)
        (issuer_id_map["Kilimanjaro Re Ltd."], instr_id_map["reinsurance"], "2014-04-24", 250_000, "USD", "SE US Named-Storm"),
        (issuer_id_map["Kilimanjaro Re Ltd."], instr_id_map["reinsurance"], "2015-12-01", 300_000, "USD", "NA Earthquake"),

        # Kilimanjaro notes outside the target years (should be ignored by year filter)
        (issuer_id_map["Kilimanjaro Re Ltd."], instr_id_map["notes"], "2013-05-20", 300_000, "USD", "Series 2013-A"),
        (issuer_id_map["Kilimanjaro Re Ltd."], instr_id_map["notes"], "2016-02-10", 400_000, "USD", "Series 2016-1"),

        # Another issuer issuing notes in the years of interest (should be ignored by issuer filter)
        (issuer_id_map["Everest Re Ltd."], instr_id_map["notes"], "2014-09-30", 320_000, "USD", "Everest Cat 2014-1"),

        # A non-note instrument for another issuer
        (issuer_id_map["Pineapple Capital Trust"], instr_id_map["subordinated debt"], "2015-06-15", 150_000, "USD", "6.0% Subordinated"),
    ]

    cur.executemany(
        """
        INSERT INTO issuances (
            issuer_id, instrument_id, issue_date, amount_thousand, currency, series_name
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        issuances,
    )

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB should be created",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
