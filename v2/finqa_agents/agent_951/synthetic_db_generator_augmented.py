import argparse
import sqlite3
from typing import Dict, Tuple, List

"""
synthetic_db_generator_augmented.py
-------------------------------------------------
Constructs a **richer / more realistic** SQLite database than the minimal
version produced in step-2.  The goal is to introduce additional tables,
entities and (irrelevant) data that make the environment harder for an agent
while keeping the information necessary to answer the question intact and
accessible – albeit through a slightly longer reasoning chain.

Schema
======
organizations
    org_id      INTEGER PRIMARY KEY
    org_name    TEXT UNIQUE NOT NULL

snapshots
    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT
    org_id      INTEGER NOT NULL REFERENCES organizations(org_id)
    year        INTEGER NOT NULL
    date_label  TEXT    NOT NULL          -- e.g. "december 31"

liabilities
    liability_id    INTEGER PRIMARY KEY AUTOINCREMENT
    snapshot_id     INTEGER NOT NULL REFERENCES snapshots(snapshot_id)
    category_name   TEXT    NOT NULL      -- e.g. "residential mortgages"
    amount_millions REAL    NOT NULL

The data required to answer the question is **only** in the PNC-labeled rows
for year 2011 / "december 31":
    residential mortgages  ->  83
    home equity            ->  47
The *total* is **not** directly stored; it must be derived by summing all
categories that share the same snapshot.

Additional (distractor) rows for other organizations / years are inserted so
that uninformed agents may take a wrong turn.
"""

# ---------------------------------------------------------------------------
# Static data definitions
# ---------------------------------------------------------------------------

ORGANIZATIONS: List[Tuple[int, str]] = [
    (1, "PNC Financial Services Group"),
    (2, "ABC National Bank"),
    (3, "XYZ Credit Union"),
]

# (org_id, year, date_label)
RAW_SNAPSHOTS: List[Tuple[int, int, str]] = [
    (1, 2011, "january 1"),
    (1, 2011, "december 31"),
    (1, 2010, "december 31"),
    (2, 2011, "december 31"),
    (2, 2011, "january 1"),
    (3, 2011, "december 31"),
]

# Liabilities keyed by (org_id, year, date_label)
# Each entry is a list of (category_name, amount_millions)
LIABILITY_PAYLOAD: Dict[Tuple[int, int, str], List[Tuple[str, float]]] = {
    # ---------------- PNC (org_id = 1) -----------------
    (1, 2011, "january 1"): [
        ("residential mortgages", 144.0),
        ("home equity",           150.0),
    ],
    (1, 2011, "december 31"): [
        ("residential mortgages", 83.0),
        ("home equity",           47.0),
    ],
    (1, 2010, "december 31"): [
        ("residential mortgages", 144.0),
        ("home equity",           150.0),
    ],

    # --------------- Distractor Organizations --------------
    (2, 2011, "december 31"): [
        ("residential mortgages", 110.0),
        ("home equity",            55.0),
        ("commercial loans",      320.0),
    ],
    (2, 2011, "january 1"): [
        ("residential mortgages", 108.0),
        ("home equity",            60.0),
        ("commercial loans",      340.0),
    ],
    (3, 2011, "december 31"): [
        ("residential mortgages", 77.0),
        ("home equity",           22.0),
        ("auto loans",            99.0),
    ],
}


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_db(path: str = "synthetic_finance.db") -> None:
    """Create the augmented SQLite database at *path* (overwrites if exists)."""

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop previous incarnation (idempotent)
    cur.executescript(
        """
        DROP TABLE IF EXISTS liabilities;
        DROP TABLE IF EXISTS snapshots;
        DROP TABLE IF EXISTS organizations;
        """
    )

    # Create new schema
    cur.executescript(
        """
        CREATE TABLE organizations (
            org_id   INTEGER PRIMARY KEY,
            org_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE snapshots (
            snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
            org_id      INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            date_label  TEXT    NOT NULL,
            FOREIGN KEY (org_id) REFERENCES organizations(org_id)
        );

        CREATE TABLE liabilities (
            liability_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id     INTEGER NOT NULL,
            category_name   TEXT    NOT NULL,
            amount_millions REAL    NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES snapshots(snapshot_id)
        );
        """
    )

    # Insert organizations
    cur.executemany(
        "INSERT INTO organizations (org_id, org_name) VALUES (?, ?);",
        ORGANIZATIONS,
    )

    # Insert snapshots and keep a mapping to their auto-generated IDs
    snapshot_key_to_id: Dict[Tuple[int, int, str], int] = {}
    for org_id, yr, label in RAW_SNAPSHOTS:
        cur.execute(
            "INSERT INTO snapshots (org_id, year, date_label) VALUES (?, ?, ?);",
            (org_id, yr, label.lower()),
        )
        snapshot_id = cur.lastrowid
        snapshot_key_to_id[(org_id, yr, label.lower())] = snapshot_id

    # Populate liabilities using the mapping
    for key, rows in LIABILITY_PAYLOAD.items():
        snapshot_id = snapshot_key_to_id[key]
        cur.executemany(
            "INSERT INTO liabilities (snapshot_id, category_name, amount_millions) VALUES (?, ?, ?);",
            [(snapshot_id, cat.lower(), amt) for cat, amt in rows],
        )

    # Helpful indices
    cur.executescript(
        """
        CREATE INDEX idx_snapshots_basic ON snapshots(org_id, year, date_label);
        CREATE INDEX idx_liab_snapshot   ON liabilities(snapshot_id);
        CREATE INDEX idx_liab_cat        ON liabilities(category_name);
        """
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database that contains more complex structure "
                    "while still holding the key data needed for the evaluation task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
