import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic DB – Augmented version                                            #
# ---------------------------------------------------------------------------#
# We introduce a richer schema compared with the original environment so that #
# the agent has to traverse multiple entities (category -> yearly cost ->     #
# percentage-growth) in order to arrive at the desired difference in          #
# percentage-points.                                                          #
###############################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create or reset an SQLite database located at `db_path`."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Master list of categories (cost buckets)
    cur.execute(
        """
        CREATE TABLE categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        );
        """
    )

    # Yearly nominal costs *per* category (values are completely synthetic)
    cur.execute(
        """
        CREATE TABLE category_costs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER      NOT NULL REFERENCES categories(id),
            fiscal_year  INTEGER      NOT NULL,
            cost_value   REAL         NOT NULL,
            UNIQUE(category_id, fiscal_year)
        );
        """
    )

    # Intentionally irrelevant table – acts as clutter.
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            target_name   TEXT,
            acquisition_year INTEGER,
            cost_million  REAL
        );
        """
    )

    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    """Populate the augmented DB with synthetic but coherent data."""
    cur = conn.cursor()

    # -------------
    # Categories
    # -------------
    categories = [
        "data center cost",
        "compensation cost and related benefits",
        "depreciation expense",
        "royalty cost",
        "amortization of purchased intangibles",
        "various individually insignificant items"
    ]
    cur.executemany("INSERT INTO categories(name) VALUES (?)", [(c,) for c in categories])

    # Helper to look-up the freshly inserted ids
    cur.execute("SELECT id, name FROM categories")
    id_map = {name: cid for cid, name in cur.fetchall()}

    # -------------
    # Yearly costs
    # -------------
    costs: List[Tuple[int, int, float]] = []  # (category_id, fiscal_year, cost_value)

    # The *only* row that matters for the answer.
    # Values chosen so that percentage increases are 11 % from 2012→2013 and
    # 10 % from 2013→2014.
    dc_id = id_map["data center cost"]
    costs.extend([
        (dc_id, 2012, 200.0),                # base
        (dc_id, 2013, 222.0),                # 11 % ↑  (200 → 222)
        (dc_id, 2014, 244.2),                # 10 % ↑  (222 → 244.2)
    ])

    # ---------- Add plenty of distracting noise ----------
    import random, itertools
    random.seed(42)

    for name in categories:
        if name == "data center cost":
            continue  # already added
        cid = id_map[name]
        base = random.uniform(80, 300)
        # fabricate 2012-2015 data
        for year in range(2012, 2016):
            # Each consecutive year fluctuates randomly between -5 % and +8 %
            if year == 2012:
                value = base
            else:
                prev_value = next(v for (c_, y_, v) in costs if c_ == cid and y_ == year - 1)
                value = prev_value * (1 + random.uniform(-0.05, 0.08))
            costs.append((cid, year, round(value, 2)))

    cur.executemany(
        "INSERT INTO category_costs(category_id, fiscal_year, cost_value) VALUES (?,?,?)",
        costs,
    )

    # -------------
    # Irrelevant acquisitions table (noise)
    # -------------
    acquisitions_data = [
        ("Behance", 2013, 150.0),
        ("Neolane", 2013, 600.0),
        ("Omniture", 2009, 1800.0),
        ("Figma", 2022, 20000.0),
    ]
    cur.executemany(
        "INSERT INTO acquisitions(target_name, acquisition_year, cost_million) VALUES (?,?,?)",
        acquisitions_data,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
