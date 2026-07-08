import argparse
import sqlite3
from pathlib import Path

"""
This *augmented* database generator builds a richer (and noisier) schema than
`synthetic_db_generator.py` so that answering the same question requires
navigating through several tables instead of reading a single row.

Schema (v2 – augmented)
-----------------------
1. space_types
   • id          INTEGER  PRIMARY KEY
   • name        TEXT     UNIQUE        -- e.g. "retail", "office"

2. lease_policies
   • id          INTEGER  PRIMARY KEY
   • code        TEXT     UNIQUE        -- opaque policy code, e.g. "STD_RETL_2007"
   • description TEXT

3. space_policy_mapping             -- M-to-N, but here 1-to-1 for simplicity
   • space_type_id  INTEGER  REFERENCES space_types(id)
   • policy_id      INTEGER  REFERENCES lease_policies(id)

4. lease_policy_terms               -- actual min / max years live here
   • policy_id     INTEGER  PRIMARY KEY REFERENCES lease_policies(id)
   • min_years     INTEGER
   • max_years     INTEGER

5. lease_renewal_options  (distractor table – not used for the answer)
   • id            INTEGER PRIMARY KEY
   • policy_id     INTEGER  REFERENCES lease_policies(id)
   • min_extra     INTEGER      -- min renewal years
   • max_extra     INTEGER

6. fake_financials        (large distractor table to mislead agents)
   • id            INTEGER PRIMARY KEY
   • report_year   INTEGER
   • narrative     TEXT

Only a *subset* of this schema is required to derive the correct answer, but
all tables are created to increase search space complexity.
"""


# ---------------------------------------------------------------------------
# Data to insert
# ---------------------------------------------------------------------------

SPACE_TYPES = [
    ("retail",),
    ("office",),
    ("warehouse",),
    ("kiosk",),    # extra noise
]

LEASE_POLICIES = [
    ("STD_RETL_2007", "Standard retail leases enacted in 2007"),
    ("OFF_SHRT_2010", "Short-term office space leases"),
    ("WH_LONG_2005", "Long-term warehouse leases"),
    ("KIOSK_PROMO", "Promotional short-term kiosk leases"),
]

# mapping: (space_type_name, policy_code)
SPACE_POLICY_MAPPING = [
    ("retail", "STD_RETL_2007"),
    ("office", "OFF_SHRT_2010"),
    ("warehouse", "WH_LONG_2005"),
    ("kiosk", "KIOSK_PROMO"),
]

# lease terms keyed by policy_code
LEASE_POLICY_TERMS = {
    "STD_RETL_2007": (5, 20),   # <-- the relevant numbers from the scenario!
    "OFF_SHRT_2010": (3, 10),
    "WH_LONG_2005": (1, 25),
    "KIOSK_PROMO": (1, 2),
}

# renewal options – purely a distraction
LEASE_RENEWAL_OPTIONS = [
    # (policy_code, min_extra, max_extra)
    ("STD_RETL_2007", 3, 7),
    ("OFF_SHRT_2010", 1, 3),
    ("WH_LONG_2005", 5, 10),
    ("KIOSK_PROMO", 0, 1),
]

# fake financial narratives (noise)
FAKE_FINANCIAL_ROWS = [
    (2005, "The company experienced a mild contraction in the office segment."),
    (2006, "Warehouse demand increased due to international expansion."),
    (2007, "Introduction of promotional kiosk leases boosted short-term revenue."),
    (2008, "Retail renovations led to temporary closures of several locations."),
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: Path) -> None:
    """Create the augmented SQLite database at *db_path* (overwriting any existing file)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS space_types;
        DROP TABLE IF EXISTS lease_policies;
        DROP TABLE IF EXISTS space_policy_mapping;
        DROP TABLE IF EXISTS lease_policy_terms;
        DROP TABLE IF EXISTS lease_renewal_options;
        DROP TABLE IF EXISTS fake_financials;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE space_types (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE lease_policies (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE space_policy_mapping (
            space_type_id INTEGER NOT NULL,
            policy_id     INTEGER NOT NULL,
            FOREIGN KEY(space_type_id) REFERENCES space_types(id),
            FOREIGN KEY(policy_id)     REFERENCES lease_policies(id),
            PRIMARY KEY (space_type_id, policy_id)
        );

        CREATE TABLE lease_policy_terms (
            policy_id INTEGER PRIMARY KEY,
            min_years INTEGER NOT NULL,
            max_years INTEGER NOT NULL,
            FOREIGN KEY(policy_id) REFERENCES lease_policies(id)
        );

        CREATE TABLE lease_renewal_options (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            policy_id  INTEGER NOT NULL,
            min_extra  INTEGER NOT NULL,
            max_extra  INTEGER NOT NULL,
            FOREIGN KEY(policy_id) REFERENCES lease_policies(id)
        );

        CREATE TABLE fake_financials (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            report_year INTEGER,
            narrative   TEXT
        );
        """
    )

    # Populate space_types
    cur.executemany("INSERT INTO space_types (name) VALUES (?)", SPACE_TYPES)

    # Populate lease_policies
    cur.executemany(
        "INSERT INTO lease_policies (code, description) VALUES (?, ?)",
        LEASE_POLICIES,
    )

    # Build mapping
    for space_name, policy_code in SPACE_POLICY_MAPPING:
        cur.execute("SELECT id FROM space_types WHERE name = ?", (space_name,))
        space_id = cur.fetchone()[0]
        cur.execute("SELECT id FROM lease_policies WHERE code = ?", (policy_code,))
        policy_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO space_policy_mapping (space_type_id, policy_id) VALUES (?, ?)",
            (space_id, policy_id),
        )

    # Populate lease_policy_terms
    for policy_code, (min_y, max_y) in LEASE_POLICY_TERMS.items():
        cur.execute("SELECT id FROM lease_policies WHERE code = ?", (policy_code,))
        policy_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO lease_policy_terms (policy_id, min_years, max_years) VALUES (?, ?, ?)",
            (policy_id, min_y, max_y),
        )

    # Populate renewal options (distractors)
    for policy_code, min_extra, max_extra in LEASE_RENEWAL_OPTIONS:
        cur.execute("SELECT id FROM lease_policies WHERE code = ?", (policy_code,))
        policy_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO lease_renewal_options (policy_id, min_extra, max_extra) VALUES (?, ?, ?)",
            (policy_id, min_extra, max_extra),
        )

    # Insert fake financial narratives
    cur.executemany(
        "INSERT INTO fake_financials (report_year, narrative) VALUES (?, ?)",
        FAKE_FINANCIAL_ROWS,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be generated (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(Path(args.output))


if __name__ == "__main__":
    main()
