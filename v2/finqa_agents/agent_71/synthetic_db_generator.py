import argparse
import sqlite3
from pathlib import Path

"""Synthetic DB generator for the WestRock acquisition scenario.

The database is just complex enough to capture the information
necessary to answer the question:
    "How much of the cost of the Star Pizza acquisition was NOT goodwill
    and intangible assets?"

Schema (v1 – non-augmented):
-------------------------------------------------------------
acquisitions
    id               INTEGER PRIMARY KEY
    name             TEXT UNIQUE            -- e.g. "Star Pizza"
    purchase_price   REAL                   -- in millions USD

allocations
    id               INTEGER PRIMARY KEY
    acquisition_id   INTEGER               -- FK → acquisitions.id
    allocation_type  TEXT                  -- e.g. "goodwill",
                                           --      "customer_relationship_intangibles"
    amount           REAL                  -- in millions USD

Only the Star Pizza records are strictly required, but we seed a few
other acquisitions as well – this will already give the agent a bit of
noise to handle.  Additional complexity will be introduced in the
*augmented* version of the database.
"""

# ---------------------------------------------------------------------------
# Data to seed
# ---------------------------------------------------------------------------
ACQUISITIONS = [
    # name, purchase_price (in millions USD)
    ("Star Pizza", 34.6),
    ("Packaging Acquisition", 94.1),
    ("SP Fiber", 278.8),
]

# For readability we’ll map allocation records using the acquisition name.
# Each item: (acquisition_name, allocation_type, amount in millions)
ALLOCATIONS = [
    ("Star Pizza", "customer_relationship_intangibles", 24.8),
    ("Star Pizza", "goodwill", 2.2),

    ("Packaging Acquisition", "customer_relationship_intangibles", 10.5),
    ("Packaging Acquisition", "goodwill", 9.3),

    # Intentionally mix a non-intangible allocation for distraction.
    ("SP Fiber", "property_plant_and_equipment", 55.0),
]


# ---------------------------------------------------------------------------
# Helper – create folders if they do not exist
# ---------------------------------------------------------------------------

def _ensure_parent_dirs(filepath: Path):
    filepath.parent.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic finance SQLite database for the acquisition scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    _ensure_parent_dirs(db_path)

    if db_path.exists():
        db_path.unlink()  # Start fresh each time so the script is idempotent.

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL,
            purchase_price REAL        NOT NULL  -- in millions USD
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE allocations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id  INTEGER      NOT NULL REFERENCES acquisitions(id),
            allocation_type TEXT         NOT NULL,
            amount          REAL         NOT NULL -- in millions USD
        );
        """
    )

    # ---------------------------------------------------------------------
    # Seed data
    # ---------------------------------------------------------------------
    name_to_id = {}
    for name, price in ACQUISITIONS:
        cur.execute(
            "INSERT INTO acquisitions (name, purchase_price) VALUES (?, ?);",
            (name, price),
        )
        name_to_id[name] = cur.lastrowid

    for acq_name, alloc_type, amt in ALLOCATIONS:
        acq_id = name_to_id[acq_name]
        cur.execute(
            "INSERT INTO allocations (acquisition_id, allocation_type, amount) VALUES (?, ?, ?);",
            (acq_id, alloc_type, amt),
        )

    conn.commit()
    conn.close()

    print(f"Synthetic finance DB generated at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
