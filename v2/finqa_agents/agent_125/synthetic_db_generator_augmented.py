import argparse
import os
import sqlite3
from typing import Dict, Tuple

"""
synthetic_db_generator_augmented.py
=================================================
This *augmented* database generator builds a richer, more
realistic schema for the OCI (Other Comprehensive Income)
information that underlies the question:
    "What percent of total accumulated other comprehensive income is from 2007?"

Compared with the minimal version, the augmented DB now has:
1. Separate tables for components, yearly balances and yearly OCI changes.
2. Rows for **every** component shown in the disclosure – not only the total –
   plus a few *decoy* components so that the relevant information is harder to
   find programmatically.
3. Additional (irrelevant) years for noise.

Schema
------
oci_components (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT UNIQUE                -- e.g. "foreign currency translation"
)

oci_balances (
    component_id INTEGER,                 -- FK → oci_components.id
    year         INTEGER,                 -- Fiscal year-end (e.g. 2007)
    balance      REAL,                    -- Balance at 31-Dec of the year (millions)
    PRIMARY KEY (component_id, year),
    FOREIGN KEY (component_id) REFERENCES oci_components(id)
)

oci_changes (
    component_id INTEGER,                 -- FK → oci_components.id
    year         INTEGER,                 -- Year in which OCI recognised
    change       REAL,                    -- OCI recognised during that year (millions)
    PRIMARY KEY (component_id, year),
    FOREIGN KEY (component_id) REFERENCES oci_components(id)
)
"""

# --------------------------------------------------------------------------------------
# Data used to populate the DB.
# All numbers are expressed in *millions of USD* exactly as in the disclosure.
# The question ultimately targets the "accumulated other comprehensive income" component.
# --------------------------------------------------------------------------------------

data_2006_2007: Dict[str, Tuple[float, float, float]] = {
    # name : (balance_2006, oci_change_2007, balance_2007)
    "foreign currency translation": (267.7, 101.1, 368.8),
    "foreign currency hedges": (-22.6, -22.8, -45.4),
    "unrealized gains (losses) on securities": (-0.5, -1.4, -1.9),
    "unrecognized prior service cost and unrecognized (gain) / loss in actuarial assumptions": (-35.4, 4.2, -31.2),
    "accumulated other comprehensive income": (209.2, 81.1, 290.3),
}

# A couple of extra components for distraction
extra_components: Dict[str, Tuple[float, float, float]] = {
    "cash flow hedges": (15.0, -3.5, 11.5),
    "available-for-sale securities": (42.0, 5.0, 47.0),
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE oci_components (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE oci_balances (
            component_id INTEGER,
            year         INTEGER,
            balance      REAL,
            PRIMARY KEY (component_id, year),
            FOREIGN KEY (component_id) REFERENCES oci_components(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE oci_changes (
            component_id INTEGER,
            year         INTEGER,
            change       REAL,
            PRIMARY KEY (component_id, year),
            FOREIGN KEY (component_id) REFERENCES oci_components(id)
        )
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert all components (real + decoy)
    all_components = {**data_2006_2007, **extra_components}
    for comp_name in all_components.keys():
        cur.execute("INSERT INTO oci_components (name) VALUES (?)", (comp_name,))

    conn.commit()

    # Helper: fetch component_id quickly
    cur.execute("SELECT id, name FROM oci_components")
    id_map = {name: cid for cid, name in cur.fetchall()}

    # Insert balances and OCI changes for the years 2006 & 2007
    for name, (bal_2006, change_2007, bal_2007) in all_components.items():
        cid = id_map[name]
        cur.execute(
            "INSERT INTO oci_balances (component_id, year, balance) VALUES (?, ?, ?)",
            (cid, 2006, bal_2006),
        )
        cur.execute(
            "INSERT INTO oci_balances (component_id, year, balance) VALUES (?, ?, ?)",
            (cid, 2007, bal_2007),
        )
        cur.execute(
            "INSERT INTO oci_changes (component_id, year, change) VALUES (?, ?, ?)",
            (cid, 2007, change_2007),
        )

    # Add *noise* for unrelated years (2005 & 2008)
    for name in all_components.keys():
        cid = id_map[name]
        # fabricate some balances and OCI changes – irrelevant to the answer
        bal_2005 = round(all_components[name][0] * 0.8, 2)
        bal_2008 = round(all_components[name][2] * 1.1, 2)
        change_2005 = round((bal_2005 - (bal_2005 / 1.1)), 2)
        change_2008 = round((bal_2008 - all_components[name][2]), 2)

        cur.execute(
            "INSERT INTO oci_balances (component_id, year, balance) VALUES (?, ?, ?)",
            (cid, 2005, bal_2005),
        )
        cur.execute(
            "INSERT INTO oci_balances (component_id, year, balance) VALUES (?, ?, ?)",
            (cid, 2008, bal_2008),
        )
        cur.execute(
            "INSERT INTO oci_changes (component_id, year, change) VALUES (?, ?, ?)",
            (cid, 2005, change_2005),
        )
        cur.execute(
            "INSERT INTO oci_changes (component_id, year, change) VALUES (?, ?, ?)",
            (cid, 2008, change_2008),
        )

    conn.commit()


def create_db(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
