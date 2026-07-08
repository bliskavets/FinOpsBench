import argparse
import os
import random
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# This AUGMENTED data-generator builds a considerably richer schema than the
# minimal one.  The correct information is still there – just embedded a few
# joins away and surrounded by plenty of distracting data.
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core entities
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS lease_payment;
        DROP TABLE IF EXISTS year_label;
        DROP TABLE IF EXISTS lease_type;

        CREATE TABLE lease_type (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL            -- e.g. "operating", "capital"
        );

        CREATE TABLE year_label (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            label   TEXT UNIQUE NOT NULL,        -- e.g. "2010", "later years"
            seq     INTEGER,                     -- numeric ordering helper
            is_total INTEGER DEFAULT 0           -- 1 for the grand-total row
        );

        -- The *truth* the agent ultimately needs is here, but only reachable
        -- through IDs that must be looked-up first.
        CREATE TABLE lease_payment (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_type_id   INTEGER NOT NULL,
            year_label_id   INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (lease_type_id) REFERENCES lease_type (id),
            FOREIGN KEY (year_label_id) REFERENCES year_label (id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Distraction / noise – NOT needed for the answer, but makes exploration
    # harder for a naïve agent.
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS asset_category;
        DROP TABLE IF EXISTS asset;
        DROP TABLE IF EXISTS lease_contract;
        DROP TABLE IF EXISTS contract_payment;

        CREATE TABLE asset_category (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL           -- e.g. "locomotives"
        );

        CREATE TABLE asset (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            description     TEXT,
            FOREIGN KEY (category_id) REFERENCES asset_category (id)
        );

        CREATE TABLE lease_contract (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id      INTEGER NOT NULL,
            lease_type_id INTEGER NOT NULL,
            start_year    INTEGER,
            end_year      INTEGER,
            FOREIGN KEY (asset_id)      REFERENCES asset (id),
            FOREIGN KEY (lease_type_id) REFERENCES lease_type (id)
        );

        CREATE TABLE contract_payment (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id     INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            cash_amount     INTEGER NOT NULL,
            FOREIGN KEY (contract_id) REFERENCES lease_contract (id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Helper to bulk-insert rows and return their auto-generated IDs.
# ---------------------------------------------------------------------------

def _insert_and_return_ids(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]) -> List[int]:
    ids = []
    for row in rows:
        cur.execute(stmt, row)
        ids.append(cur.lastrowid)
    return ids


# ---------------------------------------------------------------------------
# Populate the core tables with the figures from the disclosure *plus* plenty
# of irrelevant clutter.
# ---------------------------------------------------------------------------

def populate_core_lease_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1) Lease types – the ones relevant for the task plus a few extras
    lease_types = [
        ("operating",),
        ("capital",),
        ("real_estate",),       # noise
        ("equipment",),         # noise
    ]
    lease_type_ids = _insert_and_return_ids(cur, "INSERT INTO lease_type(name) VALUES (?);", lease_types)
    lt_map = {name: _id for (_id, (name,)) in zip(lease_type_ids, lease_types)}

    # 2) Year labels (the agent will need to look these up)
    year_labels_in_order = [
        ("2010", 1, 0),
        ("2011", 2, 0),
        ("2012", 3, 0),
        ("2013", 4, 0),
        ("2014", 5, 0),
        ("later years", 6, 0),
        ("total minimum lease payments", 99, 1),
        ("amount representing interest", 100, 0),  # noise – not used
        ("present value of minimum lease payments", 101, 0),  # noise
    ]
    year_label_ids = _insert_and_return_ids(cur,
        "INSERT INTO year_label(label, seq, is_total) VALUES (?, ?, ?);",
        year_labels_in_order,
    )
    yl_map = {label: _id for (_id, (label, *_)) in zip(year_label_ids, year_labels_in_order)}

    # 3) Insert the *true* operating + capital figures that matter.
    op_rows = [
        (lt_map["operating"], yl_map["2010"], 576),
        (lt_map["operating"], yl_map["2011"], 570),
        (lt_map["operating"], yl_map["2012"], 488),
        (lt_map["operating"], yl_map["2013"], 425),
        (lt_map["operating"], yl_map["2014"], 352),
        (lt_map["operating"], yl_map["later years"], 2901),
        (lt_map["operating"], yl_map["total minimum lease payments"], 5312),
    ]
    cap_rows = [
        (lt_map["capital"], yl_map["2010"], 290),
        (lt_map["capital"], yl_map["2011"], 292),
        (lt_map["capital"], yl_map["2012"], 247),
        (lt_map["capital"], yl_map["2013"], 256),
        (lt_map["capital"], yl_map["2014"], 267),
        (lt_map["capital"], yl_map["later years"], 1623),
        (lt_map["capital"], yl_map["total minimum lease payments"], 2975),
    ]

    # 4) Add a bunch of irrelevant rows for the noise lease types so that the
    #    DB is *much* larger than strictly necessary.
    noisy_rows: List[Tuple[int, int, int]] = []
    random.seed(42)
    for noise_type in ("real_estate", "equipment"):
        for yl in ["2010", "2011", "2012", "2013", "2014", "later years", "total minimum lease payments"]:
            # generate random amounts that do *not* interfere with true data
            amt = random.randint(100, 4000)
            noisy_rows.append((lt_map[noise_type], yl_map[yl], amt))

    all_lease_rows = op_rows + cap_rows + noisy_rows
    cur.executemany(
        "INSERT INTO lease_payment(lease_type_id, year_label_id, amount_millions) VALUES (?, ?, ?);",
        all_lease_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Populate distraction tables just with synthetic fluff so that an agent might
# wander down irrelevant paths.
# ---------------------------------------------------------------------------

def populate_noise_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Asset categories & assets
    categories = [("locomotives",), ("freight cars",), ("office space",)]
    cat_ids = _insert_and_return_ids(cur, "INSERT INTO asset_category(name) VALUES (?);", categories)

    assets: List[Tuple[int, str]] = []
    for cat_id in cat_ids:
        for i in range(3):
            assets.append((cat_id, f"Asset-{cat_id}-{i}"))
    asset_ids = _insert_and_return_ids(cur, "INSERT INTO asset(category_id, description) VALUES (?, ?);", assets)

    # Lease contracts referencing the *noise* lease types and assets.
    # None of this is necessary for the real answer.
    lease_type_ids = {row[0]: idx + 1 for idx, row in enumerate(categories)}  # dummy mapping just for noise

    contracts: List[Tuple[int, int, int, int]] = []
    for asset_id in asset_ids:
        lt_id = random.choice([1, 2, 3, 4])  # random lease_type_id
        start = random.choice([2005, 2007, 2009])
        contracts.append((asset_id, lt_id, start, start + 10))
    contract_ids = _insert_and_return_ids(cur,
        "INSERT INTO lease_contract(asset_id, lease_type_id, start_year, end_year) VALUES (?, ?, ?, ?);",
        contracts,
    )

    # Payment rows for the contracts
    payment_rows: List[Tuple[int, int, int]] = []
    for cid in contract_ids:
        for yr in range(2010, 2016):
            payment_rows.append((cid, yr, random.randint(5, 50)))
    cur.executemany(
        "INSERT INTO contract_payment(contract_id, year, cash_amount) VALUES (?, ?, ?);",
        payment_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# MAIN entry-point – builds the database at the requested path.
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB with noisy schema.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File-path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Start from a clean slate each run
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_lease_data(conn)
        populate_noise_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
