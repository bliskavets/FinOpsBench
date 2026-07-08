import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

"""
synthetic_db_generator_augmented.py  – FIXED VERSION
----------------------------------------------------
The previous version crashed when it was executed **after** the simple
`synthetic_db_generator.py` because the legacy database already contained an
`acquisitions` table *without* the new `region_id` column.  SQLite therefore
refused the INSERT that referenced the (missing) column.

Fixes implemented:
1.  If a database already exists at the requested path, **delete** it before
    creating the new (augmented) one.  This guarantees that the fresh schema
    – including the `region_id` column and all other additions – is created
    from scratch.
2.  Table-creation order changed so that `regions` comes **before**
    `acquisitions`, avoiding forward references in foreign-key constraints.

Nothing else in the business logic has been altered.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _rand_date(start_year: int = 2005, end_year: int = 2021) -> str:
    """Return a random ISO date string within the given year range."""
    start_dt = datetime(start_year, 1, 1)
    end_dt   = datetime(end_year,   12, 31)
    delta    = end_dt - start_dt
    rand_dt  = start_dt + timedelta(days=random.randint(0, delta.days))
    return rand_dt.strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Schema & Seeding
# ---------------------------------------------------------------------------

def create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # 0️⃣  Make sure foreign keys are enforced
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Dimension / master tables first (so FKs resolve cleanly)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE regions (
            id   INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_categories (
            id            INTEGER PRIMARY KEY,
            name          TEXT NOT NULL,
            tangible_flag INTEGER  -- 1 = tangible, 0 = intangible, NULL = aggregate
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE assets (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES asset_categories(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Fact tables / bridge tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id              INTEGER PRIMARY KEY,
            name            TEXT NOT NULL,
            acquisition_date TEXT,
            region_id       INTEGER,
            FOREIGN KEY (region_id) REFERENCES regions(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE acquisition_asset_allocations (
            id             INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            asset_id       INTEGER NOT NULL,
            amount         REAL    NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY (asset_id)       REFERENCES assets(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Decoy / narrative tables (not needed for the answer)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisition_notes (
            id             INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            note_text      TEXT,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    con.commit()


def seed_static_dimension_tables(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # Regions -----------------------------------------------------------
    cur.execute("DELETE FROM regions;")
    regions = [
        (1, "Asia-Pacific"),
        (2, "North America"),
        (3, "Europe"),
        (4, "Latin America"),
    ]
    cur.executemany("INSERT INTO regions (id, name) VALUES (?, ?);", regions)

    # Asset categories --------------------------------------------------
    cur.execute("DELETE FROM asset_categories;")
    categories = [
        (1, "Tangible",    1),
        (2, "Intangible",  0),
        (3, "Aggregate",  None),
    ]
    cur.executemany(
        "INSERT INTO asset_categories (id, name, tangible_flag) VALUES (?, ?, ?);",
        categories,
    )

    # Assets master list -----------------------------------------------
    cur.execute("DELETE FROM assets;")
    assets = [
        (1,  "goodwill",                                 2),
        (2,  "customer-related intangible assets",        2),
        (3,  "contract-based intangible assets",          2),
        (4,  "trademark",                                2),
        (5,  "property and equipment",                   1),
        (6,  "total assets acquired",                    3),
        (7,  "minority interest in equity of subsidiary",3),
        (8,  "net assets acquired",                      3),
        # Noise ---------------------------------------------------------
        (9,  "software licence",                          2),
        (10, "machinery",                                1),
        (11, "furniture and fixtures",                   1),
    ]
    cur.executemany(
        "INSERT INTO assets (id, name, category_id) VALUES (?, ?, ?);",
        assets,
    )
    con.commit()


def seed_acquisitions(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # Clean previous fact data (idempotency) ----------------------------
    cur.execute("DELETE FROM acquisition_notes;")
    cur.execute("DELETE FROM acquisition_asset_allocations;")
    cur.execute("DELETE FROM acquisitions;")

    # 1️⃣  Target acquisition -------------------------------------------
    acquisitions = [
        (1, "GPAP Philippines", "2014-06-01", 1),
    ]

    # 2️⃣  Decoy acquisitions ------------------------------------------
    extra = [
        (2, "Money Transfer Branch Locations", _rand_date(), 2),
        (3, "Discover Portfolio",              _rand_date(), 2),
        (4, "Random Tech Company",             _rand_date(), 3),
        (5, "Coffee Chain Franchise",          _rand_date(), 4),
    ]
    acquisitions.extend(extra)

    cur.executemany(
        "INSERT INTO acquisitions (id, name, acquisition_date, region_id) VALUES (?, ?, ?, ?);",
        acquisitions,
    )

    # Asset-id lookup helper -------------------------------------------
    asset_lookup = {name: asset_id for asset_id, name in cur.execute("SELECT id, name FROM assets;").fetchall()}
    def aid(asset_name: str) -> int:
        return asset_lookup[asset_name]

    # Allocations for target acquisition -------------------------------
    allocations = [
        (1, 1, aid("goodwill"),                                 6286.0),
        (2, 1, aid("customer-related intangible assets"),        3248.0),
        (3, 1, aid("contract-based intangible assets"),           952.0),
        (4, 1, aid("trademark"),                                  224.0),
        (5, 1, aid("property and equipment"),                     300.0),
        (6, 1, aid("total assets acquired"),                    11010.0),
        (7, 1, aid("minority interest in equity of subsidiary"), -132.0),
        (8, 1, aid("net assets acquired"),                      10878.0),
    ]

    # Random noise allocations for the decoys --------------------------
    next_id = len(allocations) + 1
    for acq_id in range(2, 6):
        n_assets = random.randint(3, 6)
        rand_assets = random.sample(list(asset_lookup.values()), n_assets)
        for asset_id in rand_assets:
            amount = round(random.uniform(50, 8000), 2)
            allocations.append((next_id, acq_id, asset_id, amount))
            next_id += 1

    cur.executemany(
        """
        INSERT INTO acquisition_asset_allocations (id, acquisition_id, asset_id, amount)
        VALUES (?, ?, ?, ?);
        """,
        allocations,
    )

    # Notes ------------------------------------------------------------
    notes = [
        (1, 1, "Expanded presence in the Asia-Pacific remittance corridor."),
        (2, 2, "Final tranche of the branch roll-up completed; integration ongoing."),
        (3, 3, "Acquired merchant portfolio to enable Discover card acceptance."),
        (4, 4, "Purchase of AI startup to strengthen R&D capabilities."),
        (5, 5, "Entering Latin American beverage market through franchising."),
    ]
    cur.executemany(
        "INSERT INTO acquisition_notes (id, acquisition_id, note_text) VALUES (?, ?, ?);",
        notes,
    )

    con.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)

    # 🚨  Remove pre-existing DB to avoid schema mismatches --------------
    if db_path.exists():
        db_path.unlink()

    # Ensure parent dir exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create fresh DB ----------------------------------------------------
    con = sqlite3.connect(str(db_path))
    try:
        create_schema(con)
        seed_static_dimension_tables(con)
        seed_acquisitions(con)
    finally:
        con.close()

    print(f"Augmented synthetic database generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()
