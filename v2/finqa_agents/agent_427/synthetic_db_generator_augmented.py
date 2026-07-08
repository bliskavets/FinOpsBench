import sqlite3
import argparse
import os
from typing import List, Tuple

"""
Augmented synthetic-database generator.
The original version crashed because it used the clause `ON CONFLICT(name)`
for tables that did **not** declare a UNIQUE (or PRIMARY-KEY) constraint on
`name`.  SQLite therefore raised the error:
    sqlite3.OperationalError: ON CONFLICT clause does not match any …

Fix: declare UNIQUE constraints for the relevant `name` columns so the
`ON CONFLICT` clauses become legal.  No other behaviour is changed.
"""

# ---------------------------------------------------------------------------
# Data to be inserted (all figures are in millions of US dollars)
# ---------------------------------------------------------------------------
TARGET_YEARS: List[int] = [2015, 2016, 2017]

YEARLY_SPLITS: List[Tuple[int, float, float]] = [
    # (year, transportation_fee, storage_fee)
    (2015, 68.5, 69.2),   # 68.5 + 69.2 = 137.7
    (2016, 67.0, 68.1),   # 67.0 + 68.1 = 135.1
    (2017, 71.3, 69.2),   # 71.3 + 69.2 = 140.5
]

IRRELEVANT_YEARS = [2018, 2019, 2020, 2021]
EXTRA_COMPONENT_AMOUNTS = [
    (2018, 73.0, 70.5),
    (2019, 74.1, 71.4),
    (2020, 75.2, 72.8),
    (2021, 76.3, 73.9),
]

OTHER_AGREEMENTS = [
    (
        "Exploration and Drilling Agreement",
        [
            (
                "Drilling Costs",
                [
                    ("Drillship Rental", 2015, 45.0),
                    ("Rig Leasing", 2015, 30.0),
                    ("Drillship Rental", 2016, 46.0),
                    ("Rig Leasing", 2016, 31.0),
                ],
            ),
            (
                "Surveying Costs",
                [
                    ("Seismic Study", 2015, 12.0),
                    ("Geological Mapping", 2015, 8.0),
                ],
            ),
        ],
    )
]

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor) -> None:
    """Create tables – now with proper UNIQUE constraints enabling
    `ON CONFLICT(name) DO NOTHING`."""

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS agreements (
            agreement_id INTEGER PRIMARY KEY,
            name         TEXT NOT NULL UNIQUE
        );

        /*  A (agreement_id, name) composite UNIQUE would also work, but we   */
        /*  keep it simple – names are unique across the whole database.      */
        CREATE TABLE IF NOT EXISTS cost_categories (
            category_id  INTEGER PRIMARY KEY,
            agreement_id INTEGER NOT NULL,
            name         TEXT NOT NULL UNIQUE,
            FOREIGN KEY (agreement_id) REFERENCES agreements(agreement_id)
        );

        CREATE TABLE IF NOT EXISTS cost_components (
            component_id INTEGER PRIMARY KEY,
            category_id  INTEGER NOT NULL,
            name         TEXT NOT NULL UNIQUE,
            FOREIGN KEY (category_id) REFERENCES cost_categories(category_id)
        );

        CREATE TABLE IF NOT EXISTS cost_amounts (
            amount_id     INTEGER PRIMARY KEY,
            component_id  INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY (component_id) REFERENCES cost_components(component_id)
        );
        """
    )


# ---------------------------------------------------------------------------
# Data-insertion helpers
# ---------------------------------------------------------------------------

def insert_transportation_storage_data(cur: sqlite3.Cursor) -> None:
    """Insert **relevant** data, split into two components per year."""

    # ---------------- Agreement ----------------
    cur.execute(
        "INSERT INTO agreements (name) VALUES (?) ON CONFLICT(name) DO NOTHING;",
        ("Transportation and Storage Agreement",),
    )
    agreement_id = cur.execute(
        "SELECT agreement_id FROM agreements WHERE name = ?;",
        ("Transportation and Storage Agreement",),
    ).fetchone()[0]

    # ---------------- Category -----------------
    cur.execute(
        "INSERT INTO cost_categories (agreement_id, name) VALUES (?, ?) ON CONFLICT(name) DO NOTHING;",
        (agreement_id, "Transportation and Storage Costs"),
    )
    category_id = cur.execute(
        "SELECT category_id FROM cost_categories WHERE name = ?;",
        ("Transportation and Storage Costs",),
    ).fetchone()[0]

    # ---------------- Components --------------
    for comp_name in ("Transportation Fees", "Storage Fees"):
        cur.execute(
            "INSERT INTO cost_components (category_id, name) VALUES (?, ?) ON CONFLICT(name) DO NOTHING;",
            (category_id, comp_name),
        )

    component_ids = {
        name: cur.execute(
            "SELECT component_id FROM cost_components WHERE name = ?;",
            (name,),
        ).fetchone()[0]
        for name in ("Transportation Fees", "Storage Fees")
    }

    # ---------------- Amount rows -------------
    for year, transport_cost, storage_cost in YEARLY_SPLITS + EXTRA_COMPONENT_AMOUNTS:
        cur.execute(
            """
            INSERT INTO cost_amounts (component_id, year, amount_million)
            VALUES (?, ?, ?);
            """,
            (component_ids["Transportation Fees"], year, transport_cost),
        )
        cur.execute(
            """
            INSERT INTO cost_amounts (component_id, year, amount_million)
            VALUES (?, ?, ?);
            """,
            (component_ids["Storage Fees"], year, storage_cost),
        )


def insert_irrelevant_agreements(cur: sqlite3.Cursor) -> None:
    """Insert *noise* agreements so the DB is not trivially small."""

    for agreement_name, categories in OTHER_AGREEMENTS:
        cur.execute(
            "INSERT INTO agreements (name) VALUES (?) ON CONFLICT(name) DO NOTHING;",
            (agreement_name,),
        )
        agreement_id = cur.execute(
            "SELECT agreement_id FROM agreements WHERE name = ?;",
            (agreement_name,),
        ).fetchone()[0]

        for category_name, component_rows in categories:
            cur.execute(
                "INSERT INTO cost_categories (agreement_id, name) VALUES (?, ?) ON CONFLICT(name) DO NOTHING;",
                (agreement_id, category_name),
            )
            category_id = cur.execute(
                "SELECT category_id FROM cost_categories WHERE name = ?;",
                (category_name,),
            ).fetchone()[0]

            # Ensure each *component* exists only once regardless of year rows.
            component_names = {row[0] for row in component_rows}
            for comp_name in component_names:
                cur.execute(
                    "INSERT INTO cost_components (category_id, name) VALUES (?, ?) ON CONFLICT(name) DO NOTHING;",
                    (category_id, comp_name),
                )

            comp_ids = {
                name: cur.execute(
                    "SELECT component_id FROM cost_components WHERE name = ?;",
                    (name,),
                ).fetchone()[0]
                for name in component_names
            }

            for comp_name, year, amount in component_rows:
                cur.execute(
                    """
                    INSERT INTO cost_amounts (component_id, year, amount_million)
                    VALUES (?, ?, ?);
                    """,
                    (comp_ids[comp_name], year, amount),
                )

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_transportation_storage_data(cur)
    insert_irrelevant_agreements(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic finance database (SQLite).",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB should be created",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)