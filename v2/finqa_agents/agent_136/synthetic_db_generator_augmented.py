import argparse
import os
import sqlite3
import random
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a *richer* SQLite database than the minimal version.  The goal is to
retain the critical data needed to answer the tax‐rate question while adding
extra structure, tables and "noise" rows so that an agent must navigate a
longer path (through event and category look-ups) and avoid irrelevant data.

Schema (v2 – augmented):
    events
        id              INTEGER  PK
        name            TEXT     UNIQUE              -- e.g. "OTTI Guidance Adoption"
        adoption_date   TEXT                         -- ISO date
        notes           TEXT

    adjustment_categories
        id              INTEGER  PK
        name            TEXT     UNIQUE              -- "gross", "tax", "net", etc.

    adjustments
        id              INTEGER  PK
        event_id        INTEGER  FK -> events(id)
        category_id     INTEGER  FK -> adjustment_categories(id)
        amount          REAL                       -- signed values
        currency        TEXT DEFAULT 'USD'
        notes           TEXT

    currencies  (pure distraction, never used by the correct plan)
        code            TEXT  PK
        full_name       TEXT

The answer remains encoded in the adjustments linked to the
"OTTI Guidance Adoption" event and the categories "gross" and "tax".  All
other rows are noise meant to distract.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def fresh_connection(db_path: str) -> sqlite3.Connection:
    """Open a fresh SQLite connection, guaranteeing a clean database file."""
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE events (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            adoption_date TEXT,
            notes TEXT
        );

        CREATE TABLE adjustment_categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE adjustments (
            id INTEGER PRIMARY KEY,
            event_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            currency TEXT DEFAULT 'USD',
            notes TEXT,
            FOREIGN KEY(event_id) REFERENCES events(id),
            FOREIGN KEY(category_id) REFERENCES adjustment_categories(id)
        );

        -- Extra distraction table
        CREATE TABLE currencies (
            code TEXT PRIMARY KEY,
            full_name TEXT
        );
        """
    )
    conn.commit()


def seed_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Adjustment categories
    categories = [
        "gross",
        "tax",
        "net",
        "other",  # generic catch-all for noise rows
    ]
    cur.executemany(
        "INSERT INTO adjustment_categories (name) VALUES (?)",
        [(c,) for c in categories],
    )

    # Currency reference data (noise only)
    currencies = [
        ("USD", "United States Dollar"),
        ("EUR", "Euro"),
        ("JPY", "Japanese Yen"),
    ]
    cur.executemany("INSERT INTO currencies (code, full_name) VALUES (?, ?)", currencies)

    conn.commit()


def seed_events(conn: sqlite3.Connection):
    """Insert both the relevant event and several irrelevant ones."""
    cur = conn.cursor()

    events = [
        (
            "OTTI Guidance Adoption",  # the *relevant* event
            "2009-04-01",
            "Adoption of revised guidance for other-than-temporary impairments.",
        ),
        (
            "Pension Plan Asset Disclosure",
            "2009-12-31",
            "Implementation of enhanced pension asset fair-value disclosures.",
        ),
        (
            "EPS Two-Class Method Update",
            "2008-06-30",
            "Change in EPS calculation due to share-based payment awards.",
        ),
        (
            "Derivative Instrument Disclosure",
            "2009-01-01",
            "Enhanced disclosures for equity index put options.",
        ),
    ]

    cur.executemany(
        "INSERT INTO events (name, adoption_date, notes) VALUES (?, ?, ?)", events
    )
    conn.commit()


def _get_category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM adjustment_categories WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Category '{name}' missing in DB.")
    return int(row[0])


def _get_event_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM events WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Event '{name}' missing in DB.")
    return int(row[0])


def seed_adjustments(conn: sqlite3.Connection):
    """Populate adjustments for all events, with extra noisy data."""
    cur = conn.cursor()

    # Retrieve IDs
    otti_event_id = _get_event_id(conn, "OTTI Guidance Adoption")
    pension_event_id = _get_event_id(conn, "Pension Plan Asset Disclosure")
    eps_event_id = _get_event_id(conn, "EPS Two-Class Method Update")
    derivative_event_id = _get_event_id(conn, "Derivative Instrument Disclosure")

    gross_cat = _get_category_id(conn, "gross")
    tax_cat = _get_category_id(conn, "tax")
    net_cat = _get_category_id(conn, "net")
    other_cat = _get_category_id(conn, "other")

    # --- Critical rows (answer resides here) --------------------------------
    critical_rows = [
        (otti_event_id, gross_cat, 65658.0, "USD", "Gross cumulative-effect adjustment"),
        (otti_event_id, tax_cat, -8346.0, "USD", "Tax impact on gross adjustment"),
        (otti_event_id, net_cat, 57312.0, "USD", "Net amount after tax"),
    ]

    # --- Noise rows ----------------------------------------------------------
    random.seed(42)
    noise_rows = []

    def random_amount():
        return random.uniform(-100000, 100000)

    for event_id in [pension_event_id, eps_event_id, derivative_event_id]:
        for cat_id in [gross_cat, tax_cat, net_cat, other_cat]:
            # Insert between 1-3 noisy rows per (event, category)
            for _ in range(random.randint(1, 3)):
                amt = random_amount()
                currency = random.choice(["USD", "EUR", "JPY"])
                notes = "Synthetic noise row for complexity"
                noise_rows.append((event_id, cat_id, amt, currency, notes))

    # Combine and insert
    cur.executemany(
        """
        INSERT INTO adjustments (event_id, category_id, amount, currency, notes)
        VALUES (?, ?, ?, ?, ?)
        """,
        critical_rows + noise_rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = fresh_connection(args.output)
    try:
        create_schema(conn)
        seed_reference_tables(conn)
        seed_events(conn)
        seed_adjustments(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic DB successfully written to {args.output}")


if __name__ == "__main__":
    main()
