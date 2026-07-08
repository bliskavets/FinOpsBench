import argparse
import sqlite3
from pathlib import Path
from random import uniform, randint, sample, seed

"""
synthetic_db_generator_augmented.py  – FIXED VERSION
---------------------------------------------------
Creates an augmented (more complex) SQLite database that still contains all the
information required to answer the question:
    "What percentage of the purchase price was spent on acquired technology?"

The previous version failed because duplicate (acquisition_id, component_id)
rows were inserted for some decoy acquisitions, violating the PRIMARY KEY
constraint on the *acquisition_components* table.  This version guarantees that
for every acquisition a given component type is inserted at most once by using
`random.sample` (without replacement) when selecting component IDs.
"""

################################################################################
# Schema helpers                                                                #
################################################################################

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            acquisition_year INTEGER
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS component_types (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            category TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_components (
            acquisition_id INTEGER NOT NULL,
            component_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (acquisition_id, component_id),
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY (component_id)  REFERENCES component_types(id)
        )
        """
    )
    con.commit()

################################################################################
# Data insertion helpers                                                        #
################################################################################

def insert_lookup_components(con: sqlite3.Connection) -> None:
    """Populate the *component_types* lookup table."""
    components = [
        ("net tangible assets acquired", "tangible"),
        ("acquired technology", "intangible"),
        ("tradename", "intangible"),
        ("in-process research and development", "intangible"),
        ("goodwill", "intangible"),
        ("total consideration", "meta"),
        ("contingent consideration", "meta"),
        # distractors
        ("customer relationships", "intangible"),
        ("deferred revenue", "liability"),
        ("other intangible assets", "intangible"),
    ]
    con.executemany(
        "INSERT OR IGNORE INTO component_types (name, category) VALUES (?, ?)",
        components,
    )
    con.commit()


def get_component_id(con: sqlite3.Connection, component_name: str) -> int:
    cur = con.cursor()
    cur.execute(
        "SELECT id FROM component_types WHERE lower(name) = lower(?)",
        (component_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Component '{component_name}' not found in lookup table.")
    return row[0]


def insert_emagic(con: sqlite3.Connection):
    """Insert the ground-truth Emagic GmbH acquisition and its line items."""
    cur = con.cursor()
    cur.execute(
        "INSERT INTO acquisitions (name, acquisition_year) VALUES (?, ?)",
        ("Emagic GmbH", 2002),
    )
    emagic_id = cur.lastrowid

    items = {
        "net tangible assets acquired": 2.3,
        "acquired technology": 3.8,
        "tradename": 0.8,
        "in-process research and development": 0.5,
        "goodwill": 18.6,
        "total consideration": 26.0,
    }

    rows = [
        (emagic_id, get_component_id(con, name), amt) for name, amt in items.items()
    ]
    cur.executemany(
        """
        INSERT INTO acquisition_components (acquisition_id, component_id, amount_millions)
        VALUES (?, ?, ?)
        """,
        rows,
    )
    con.commit()


def insert_decoy_acquisitions(con: sqlite3.Connection):
    """Insert several unrelated acquisitions with randomised data as noise."""
    seed(42)  # deterministic noise for reproducibility
    cur = con.cursor()

    decoy_names = [
        "Zayante Inc.",
        "Nothing Real LLC",
        "Prismo Graphics",
        "Silicon Grail Corp.",
        "RandomSoft Ltd.",
        "FooBar Imaging",
        "AlphaBeta Tech",
    ]

    # Fetch all component_type IDs for sampling
    cur.execute("SELECT id FROM component_types")
    all_component_ids = [row[0] for row in cur.fetchall()]

    for name in decoy_names:
        year = randint(1998, 2005)
        cur.execute(
            "INSERT INTO acquisitions (name, acquisition_year) VALUES (?, ?)",
            (name, year),
        )
        acq_id = cur.lastrowid

        # Select a **unique** subset of components to avoid PK conflicts
        num_components = randint(3, 7)
        chosen_ids = sample(all_component_ids, k=min(num_components, len(all_component_ids)))
        rows = [
            (acq_id, comp_id, round(uniform(0.1, 50.0), 2)) for comp_id in chosen_ids
        ]
        cur.executemany(
            "INSERT INTO acquisition_components (acquisition_id, component_id, amount_millions) VALUES (?, ?, ?)",
            rows,
        )

    con.commit()

################################################################################
# Database builder                                                              #
################################################################################

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # recreate from scratch each time
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    try:
        create_schema(con)
        insert_lookup_components(con)
        insert_emagic(con)           # ground-truth data
        insert_decoy_acquisitions(con)  # distractions
    finally:
        con.close()

################################################################################
# CLI                                                                          #
################################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB (fixed version)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file (will be overwritten)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
