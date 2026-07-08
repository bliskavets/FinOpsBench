import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

"""
Synthetic Database Generator (Augmented Version)
------------------------------------------------
This script produces a *richer* relational schema that captures multiple
business combinations, their overall purchase prices and the detailed purchase
price allocations for each acquisition.  Only one of the acquisitions — the
R2 Technology transaction (id = 1) — embeds the critical data needed for the
question we ultimately care about (percentage of purchase price represented by
goodwill).  Several additional, fully-fleshed acquisitions are inserted to add
realistic noise / complexity.

Schema
------
1. acquisitions
      id            INTEGER  PRIMARY KEY
      target_name   TEXT     UNIQUE NOT NULL
      acquisition_date TEXT  ISO-8601 date string (YYYY-MM-DD)

2. purchase_overview
      acquisition_id INTEGER PRIMARY KEY
      estimated_purchase_price_thousands INTEGER NOT NULL

3. components
      id            INTEGER PRIMARY KEY
      component_name TEXT UNIQUE NOT NULL            -- e.g. "goodwill"

4. allocation
      acquisition_id INTEGER NOT NULL
      component_id   INTEGER NOT NULL
      amount_thousands INTEGER NOT NULL
      PRIMARY KEY (acquisition_id, component_id)

      -- FKs are enforced only for documentation purposes; SQLite does not
      -- enforce by default unless PRAGMA foreign_keys = ON is executed.

The *allocation* table holds one row per (acquisition, component) pair.

Running the script creates the SQLite DB at the location provided via
--output (defaults to "synthetic_finance.db").  Existing databases at that
path will be overwritten.
"""

# ---------------------------------------------------------------------------
# Constants / Static Data
# ---------------------------------------------------------------------------

COMPONENTS_FOR_R2 = {
    "net tangible assets": 800,
    "in_process_r_and_d": 10_200,
    "developed technology and know how": 39_500,
    "customer relationship": 15_700,
    "trade name": 3_300,
    "order backlog": 800,
    "deferred income taxes": 4_400,
    "goodwill": 145_900,
}

R2_PURCHASE_PRICE = 220_600  # in thousands

# Additional component names that may appear only in the "noise" deals
EXTRA_COMPONENTS = [
    "cash",
    "inventory step-up",
    "property plant & equipment",
    "contingent consideration",
    "other intangible assets",
]

# Acquisitions to insert: a tuple of (target_name, date)
NOISE_ACQUISITIONS = [
    ("Suros Surgical Systems", "2006-07-27"),
    ("BioXYZ Diagnostics", "2007-03-11"),
]

# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------


def _random_allocation(total_components, target_total):
    """Create a random allocation so that the numbers look plausible.

    The generated values will *not* necessarily add up exactly to the given
    target_total; intentional mismatch introduces additional noise for agents.
    """
    amounts = {}
    remaining = target_total
    for i, comp in enumerate(total_components):
        if i == len(total_components) - 1:
            amt = remaining  # dump remainder
        else:
            # Pick an amount between 5% and 30% of remaining
            high = max(int(remaining * 0.3), 1)
            low = max(int(remaining * 0.05), 1)
            amt = random.randint(low, high)
            remaining -= amt
        amounts[comp] = amt
    return amounts


# ---------------------------------------------------------------------------
# Main build routine
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        cur = conn.cursor()

        # Drop tables if they exist (fresh start)
        for tbl in ("allocation", "purchase_overview", "acquisitions", "components"):
            cur.execute(f"DROP TABLE IF EXISTS {tbl}")

        # ------------------------------------------------------------------
        # Create tables
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE acquisitions (
                id INTEGER PRIMARY KEY,
                target_name TEXT UNIQUE NOT NULL,
                acquisition_date TEXT NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE purchase_overview (
                acquisition_id INTEGER PRIMARY KEY,
                estimated_purchase_price_thousands INTEGER NOT NULL,
                FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE components (
                id INTEGER PRIMARY KEY,
                component_name TEXT UNIQUE NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE allocation (
                acquisition_id INTEGER NOT NULL,
                component_id INTEGER NOT NULL,
                amount_thousands INTEGER NOT NULL,
                PRIMARY KEY (acquisition_id, component_id),
                FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id),
                FOREIGN KEY (component_id)   REFERENCES components(id)
            )
            """
        )

        # ------------------------------------------------------------------
        # Insert components (global list across all acquisitions)
        # ------------------------------------------------------------------
        component_names = list(COMPONENTS_FOR_R2.keys()) + EXTRA_COMPONENTS
        cur.executemany(
            "INSERT INTO components (component_name) VALUES (?)",
            [(name,) for name in component_names],
        )

        # Build a mapping from name -> id for convenience
        cur.execute("SELECT id, component_name FROM components")
        component_id_map = {name: cid for cid, name in cur.fetchall()}

        # ------------------------------------------------------------------
        # Insert the R2 Technology acquisition (id will be 1)
        # ------------------------------------------------------------------
        cur.execute(
            "INSERT INTO acquisitions (target_name, acquisition_date) VALUES (?, ?)",
            ("R2 Technology", "2006-07-13"),
        )
        r2_acq_id = cur.lastrowid  # should be 1

        cur.execute(
            "INSERT INTO purchase_overview (acquisition_id, estimated_purchase_price_thousands) VALUES (?, ?)",
            (r2_acq_id, R2_PURCHASE_PRICE),
        )

        # Insert allocations for R2 using the exact disclosed numbers
        for comp_name, amount in COMPONENTS_FOR_R2.items():
            comp_id = component_id_map[comp_name]
            cur.execute(
                "INSERT INTO allocation (acquisition_id, component_id, amount_thousands) VALUES (?, ?, ?)",
                (r2_acq_id, comp_id, amount),
            )

        # ------------------------------------------------------------------
        # Insert additional noisy acquisitions
        # ------------------------------------------------------------------
        for target_name, date_str in NOISE_ACQUISITIONS:
            cur.execute(
                "INSERT INTO acquisitions (target_name, acquisition_date) VALUES (?, ?)",
                (target_name, date_str),
            )
            acq_id = cur.lastrowid

            # Random purchase price between 100k and 500k (thousands)
            pur_price = random.randint(100_000, 500_000)
            cur.execute(
                "INSERT INTO purchase_overview (acquisition_id, estimated_purchase_price_thousands) VALUES (?, ?)",
                (acq_id, pur_price),
            )

            # Random allocations (use *all* component names)
            allocations = _random_allocation(component_names, pur_price)
            for comp_name, amt in allocations.items():
                comp_id = component_id_map[comp_name]
                cur.execute(
                    "INSERT INTO allocation (acquisition_id, component_id, amount_thousands) VALUES (?, ?, ?)",
                    (acq_id, comp_id, amt),
                )

        conn.commit()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database with multiple acquisitions",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()