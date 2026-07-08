import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Augmented synthetic database generator for the refinery-capacity scenario.
# -----------------------------------------------------------------------------
# Goals of the augmented version
# 1.  Increase schema complexity – split information across multiple tables and
#     add extra tables / rows that are *not* required to answer the task.
# 2.  Preserve the ability to obtain the 2008 capacity data for Robinson, IL as
#     well as the capacities for **all** refineries for 2008.
# 3.  Add irrelevant years and additional (distractor) refineries so that an
#     agent must select the correct subset of data.
# -----------------------------------------------------------------------------

################################################################################
# Data definitions (truthy data for 2008 + noise for other years / refineries)
################################################################################

# Canonical seven refineries with their 2008 capacities (kbpd)
_PRIMARY_REFINERIES: List[Tuple[str, str, str, int]] = [
    ("Garyville", "Louisiana", "Garyville, Louisiana", 256),
    ("Catlettsburg", "Kentucky", "Catlettsburg, Kentucky", 226),
    ("Robinson", "Illinois", "Robinson, Illinois", 204),
    ("Detroit", "Michigan", "Detroit, Michigan", 102),
    ("Canton", "Ohio", "Canton, Ohio", 78),
    ("Texas City", "Texas", "Texas City, Texas", 76),
    ("St. Paul Park", "Minnesota", "St. Paul Park, Minnesota", 74),
]

# A handful of distractor refineries that are *not* mentioned in the document.
# Capacities & metadata are made-up.
_DISTRACTOR_REFINERIES: List[Tuple[str, str, str]] = [
    ("Port Arthur", "Texas", "Port Arthur, Texas"),
    ("Anacortes", "Washington", "Anacortes, Washington"),
    ("Martinez", "California", "Martinez, California"),
    ("Billings", "Montana", "Billings, Montana"),
]

# Helper to create synthetic yearly capacities for any refinery (rough range)

def _generate_capacity(base: int, year: int) -> int:
    """Return a pseudo-random capacity near *base* varying by ±5 %% per year."""
    random.seed(hash((base, year)) & 0xFFFF_FFFF)  # deterministic pseudo-random
    variation_pct = random.uniform(-0.05, 0.05)
    return int(round(base * (1 + variation_pct)))


################################################################################
# Schema creation & population helpers
################################################################################

def _create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        /* Master list of refineries */
        DROP TABLE IF EXISTS refineries;
        CREATE TABLE refineries (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            city          TEXT NOT NULL,
            state         TEXT NOT NULL,
            full_location TEXT NOT NULL UNIQUE
        );

        /* Yearly crude-oil refining capacity in kbpd */
        DROP TABLE IF EXISTS refining_capacity;
        CREATE TABLE refining_capacity (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            refinery_id   INTEGER NOT NULL REFERENCES refineries(id) ON DELETE CASCADE,
            year          INTEGER NOT NULL,
            capacity_kbpd INTEGER NOT NULL,
            UNIQUE(refinery_id, year)
        );

        /* Additional table (distractor) – main products produced by each refinery */
        DROP TABLE IF EXISTS refinery_products;
        CREATE TABLE refinery_products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            refinery_id INTEGER NOT NULL REFERENCES refineries(id) ON DELETE CASCADE,
            product     TEXT NOT NULL
        );
        """
    )
    conn.commit()


def _populate_refineries(conn: sqlite3.Connection) -> None:
    """Insert canonical and distractor refinery rows into *refineries*."""
    rows: List[Tuple[str, str, str]] = [r[:3] for r in _PRIMARY_REFINERIES] + _DISTRACTOR_REFINERIES
    conn.executemany(
        "INSERT INTO refineries (city, state, full_location) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def _populate_capacity(conn: sqlite3.Connection) -> None:
    """Insert capacity rows for 2007-2009 (inclusive) for *all* refineries."""
    cur = conn.execute("SELECT id, full_location FROM refineries")
    refinery_rows = cur.fetchall()

    rows: List[Tuple[int, int, int]] = []  # refinery_id, year, capacity
    for rr in refinery_rows:
        refinery_id, full_location = rr

        # Determine base capacity: if it is a primary refinery, use the true 2008
        # figure; otherwise assign a random base between 60-300 kbpd.
        base_2008 = None
        for p in _PRIMARY_REFINERIES:
            if p[2] == full_location:
                base_2008 = p[3]
                break
        if base_2008 is None:
            random.seed(hash(full_location) & 0xFFFF_FFFF)
            base_2008 = random.randint(60, 300)

        for year in (2007, 2008, 2009):
            if year == 2008:
                cap = base_2008
            else:
                cap = _generate_capacity(base_2008, year)
            rows.append((refinery_id, year, cap))

    conn.executemany(
        "INSERT INTO refining_capacity (refinery_id, year, capacity_kbpd) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def _populate_products(conn: sqlite3.Connection) -> None:
    """Insert some arbitrary products for each refinery (pure noise)."""
    possible_products = [
        "Gasoline",
        "Diesel",
        "Jet Fuel",
        "Asphalt",
        "Propylene",
        "Sulfur",
        "Kerosene",
        "Petrochemicals",
        "Fuel Oil",
    ]
    cur = conn.execute("SELECT id, full_location FROM refineries")
    entries = cur.fetchall()
    product_rows = []
    for ref_id, full_location in entries:
        random.seed(hash(full_location) & 0xFFFF_FFFF)
        n = random.randint(3, 5)
        chosen = random.sample(possible_products, n)
        product_rows.extend((ref_id, prod) for prod in chosen)

    conn.executemany(
        "INSERT INTO refinery_products (refinery_id, product) VALUES (?, ?);",
        product_rows,
    )
    conn.commit()


def build_database(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        _create_schema(conn)
        _populate_refineries(conn)
        _populate_capacity(conn)
        _populate_products(conn)


################################################################################
# CLI entry-point
################################################################################


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite DB for the refinery-capacity environment."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
