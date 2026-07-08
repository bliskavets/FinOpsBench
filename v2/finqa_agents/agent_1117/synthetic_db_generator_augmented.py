import argparse
import sqlite3
import random

"""
Augmented Synthetic DB Generator (fixed)
=======================================
This version adds richer, normalised tables compared with the basic generator
**and** makes sure we start from a clean slate so that an earlier basic DB
schema (that lacks the new columns) cannot interfere.

Key fix – we **DROP** any pre-existing tables that may have been created by the
basic generator before creating the new schema that contains `issuer_id`,
`note_balances`, etc.  This prevents the `sqlite3.OperationalError: table notes
has no column named issuer_id` failure that was observed previously.
"""

###############################################################################
# Helpers
###############################################################################

def drop_existing_tables(cur: sqlite3.Cursor) -> None:
    """Remove tables that may conflict with the new schema (if they exist)."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS coupon_rates;
        DROP TABLE IF EXISTS note_balances;
        DROP TABLE IF EXISTS notes;
        DROP TABLE IF EXISTS issuers;
        """
    )


def create_schema(cur: sqlite3.Cursor) -> None:
    """Create the full augmented schema (now from a clean slate)."""
    cur.executescript(
        """
        CREATE TABLE issuers (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE notes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL,
            issuer_id INTEGER NOT NULL,
            FOREIGN KEY (issuer_id) REFERENCES issuers(id)
        );

        CREATE TABLE note_balances (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            note_id           INTEGER NOT NULL,
            year              INTEGER NOT NULL,
            principal_million REAL NOT NULL,
            FOREIGN KEY (note_id) REFERENCES notes(id)
        );

        CREATE TABLE coupon_rates (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            note_id        INTEGER NOT NULL,
            effective_year INTEGER NOT NULL,
            rate_percent   REAL NOT NULL,
            FOREIGN KEY (note_id) REFERENCES notes(id)
        );
        """
    )


###############################################################################
# Seeding routines
###############################################################################

def seed_core_data(cur: sqlite3.Cursor) -> None:
    """Insert the *essential* rows that allow the question to be answered."""
    # 1⃣  Issuer ------------------------------------------------------------
    cur.execute("INSERT OR IGNORE INTO issuers(name) VALUES(?)", ("American Tower",))
    issuer_id = cur.execute("SELECT id FROM issuers WHERE name = ?", ("American Tower",)).fetchone()[0]

    # 2⃣  Note issue ---------------------------------------------------------
    cur.execute(
        "INSERT INTO notes(name, issuer_id) VALUES(?, ?)",
        ("7.125% notes", issuer_id),
    )
    note_id = cur.lastrowid

    # 3⃣  Principal balance (year 2005) -------------------------------------
    cur.execute(
        "INSERT INTO note_balances(note_id, year, principal_million) VALUES(?, ?, ?)",
        (note_id, 2005, 500.0),
    )

    # 4⃣  Coupon rate (effective 2005) --------------------------------------
    cur.execute(
        "INSERT INTO coupon_rates(note_id, effective_year, rate_percent) VALUES(?, ?, ?)",
        (note_id, 2005, 7.125),
    )


def seed_noise_data(cur: sqlite3.Cursor) -> None:
    """Add irrelevant data to make the environment more challenging."""
    random.seed(42)

    # Extra issuers ---------------------------------------------------------
    extra_issuers = [
        "SpectraSite",
        "GlobalTel",
        "CommsCorp",
        "TowerHoldings",
        "InfraTrust",
    ]
    for name in extra_issuers:
        cur.execute("INSERT OR IGNORE INTO issuers(name) VALUES(?)", (name,))

    issuer_ids = [row[0] for row in cur.execute("SELECT id FROM issuers").fetchall()]

    # Generate 25 random (noise) note issues --------------------------------
    for _ in range(25):
        issuer_id = random.choice(issuer_ids)
        rate = round(random.uniform(2.0, 12.5), 3)
        note_name = f"{rate:.3f}% notes"

        cur.execute("INSERT INTO notes(name, issuer_id) VALUES(?, ?)", (note_name, issuer_id))
        note_id = cur.lastrowid

        # 1‒3 yearly balances
        years = random.sample(range(2003, 2011), k=random.randint(1, 3))
        for yr in years:
            principal = round(random.uniform(50, 800), 1)  # millions
            cur.execute(
                "INSERT INTO note_balances(note_id, year, principal_million) VALUES(?, ?, ?)",
                (note_id, yr, principal),
            )

        # At least one coupon rate entry
        eff_year = random.choice(range(2003, 2011))
        cur.execute(
            "INSERT INTO coupon_rates(note_id, effective_year, rate_percent) VALUES(?, ?, ?)",
            (note_id, eff_year, rate),
        )


###############################################################################
# Main entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to (re)create",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # 1️⃣  Ensure old schema is cleared out
    drop_existing_tables(cur)

    # 2️⃣  Build new schema & seed
    create_schema(cur)
    seed_core_data(cur)
    seed_noise_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
