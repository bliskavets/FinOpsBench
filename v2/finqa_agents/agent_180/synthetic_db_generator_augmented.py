#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

Fix version – ensures that the augmented schema is **always** created even
when an older/minimal version of the SQLite file already exists.  We simply
`DROP TABLE IF EXISTS …` for every table we create before re-creating it with
our richer schema.  This avoids the previous runtime error:

    sqlite3.OperationalError: table Conduits has no column named firm_id

because the *minimal* generator had already created a `Conduits` table that
lacked the `firm_id` column.  Dropping the table first guarantees that the
new definition (with `firm_id`) is applied.

The business logic / data generation is identical to the previous attempt –
only the DDL section has been modified to drop pre-existing tables.
"""
import argparse
import random
import sqlite3
from pathlib import Path
from typing import Any, List, Tuple

def build_database(db_path: Path):
    # ---------------------------------------------------------------
    # Connect (creates the file if it doesn't yet exist)
    # ---------------------------------------------------------------
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------
    # 1️⃣  Tear-down (drop old tables so schema conflicts cannot occur)
    # ---------------------------------------------------------------
    tables_to_drop = [
        "FinancialValues",
        "FinancialMetrics",
        "FinancialPeriods",
        "Conduits",
        "ConduitTypes",
        "Firms",
    ]
    for tbl in tables_to_drop:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # ---------------------------------------------------------------
    # 2️⃣  Schema creation – augmented version
    # ---------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE Firms (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE ConduitTypes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            type_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE Conduits (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            firm_id       INTEGER NOT NULL,
            type_id       INTEGER NOT NULL,
            name          TEXT NOT NULL,
            sponsor_type  TEXT NOT NULL,        -- "self" | "third-party"
            FOREIGN KEY (firm_id)  REFERENCES Firms(id),
            FOREIGN KEY (type_id)  REFERENCES ConduitTypes(id)
        );

        CREATE TABLE FinancialPeriods (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            firm_id INTEGER NOT NULL,
            year    INTEGER NOT NULL,
            label   TEXT NOT NULL,
            FOREIGN KEY (firm_id) REFERENCES Firms(id)
        );

        CREATE TABLE FinancialMetrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE FinancialValues (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id  INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            reported   REAL NOT NULL,
            pro_forma  REAL NOT NULL,
            unit       TEXT NOT NULL,
            FOREIGN KEY (period_id)  REFERENCES FinancialPeriods(id),
            FOREIGN KEY (metric_id)  REFERENCES FinancialMetrics(id)
        );
        """
    )

    # ---------------------------------------------------------------
    # 3️⃣  Populate look-up tables
    # ---------------------------------------------------------------
    firms = [
        ("JPMorgan Chase",),
        ("Acme Bank",),
        ("Globex Capital",),
    ]
    cur.executemany("INSERT INTO Firms (name) VALUES (?);", firms)

    conduit_types = [("multi-seller",), ("single-seller",)]
    cur.executemany("INSERT INTO ConduitTypes (type_name) VALUES (?);", conduit_types)

    metrics = [("assets",), ("liabilities",), ("net income",)]
    cur.executemany("INSERT INTO FinancialMetrics (name) VALUES (?);", metrics)

    # Look-up helper dictionaries
    cur.execute("SELECT id, name FROM Firms;")
    firm_ids = {name: fid for fid, name in cur.fetchall()}

    cur.execute("SELECT id, type_name FROM ConduitTypes;")
    ctype_ids = {tname: cid for cid, tname in cur.fetchall()}

    cur.execute("SELECT id, name FROM FinancialMetrics;")
    metric_ids = {name: mid for mid, name in cur.fetchall()}

    # ---------------------------------------------------------------
    # 4️⃣  JPMorgan – the firm we actually care about
    # ---------------------------------------------------------------
    jpm_id = firm_ids["JPMorgan Chase"]
    multi_id = ctype_ids["multi-seller"]

    # Four self-sponsored multi-seller conduits
    conduits_jpm: List[Tuple[Any, ...]] = [
        (jpm_id, multi_id, "Alpha Multi-Seller", "self"),
        (jpm_id, multi_id, "Bravo Multi-Seller", "self"),
        (jpm_id, multi_id, "Charlie Multi-Seller", "self"),
        (jpm_id, multi_id, "Delta Multi-Seller", "self"),
    ]

    # Diversion / noise conduits
    diversion_conduits = [
        (jpm_id, multi_id, "Echo Conduit", "third-party"),
        (jpm_id, ctype_ids["single-seller"], "Foxtrot Conduit", "self"),
    ]

    cur.executemany(
        "INSERT INTO Conduits (firm_id, type_id, name, sponsor_type) VALUES (?, ?, ?, ?);",
        conduits_jpm + diversion_conduits,
    )

    # Financial periods – 2006, 2007, 2008
    periods_jpm = [(jpm_id, yr, f"FY{yr}") for yr in (2006, 2007, 2008)]
    cur.executemany(
        "INSERT INTO FinancialPeriods (firm_id, year, label) VALUES (?, ?, ?);",
        periods_jpm,
    )
    cur.execute("SELECT id, year FROM FinancialPeriods WHERE firm_id = ?;", (jpm_id,))
    period_ids_jpm = {year: pid for pid, year in cur.fetchall()}

    # Financial values (assets & liabilities)
    fv_rows: List[Tuple[Any, ...]] = []

    # Assets – 2007 is the key figure from the scenario
    fv_rows.append((period_ids_jpm[2007], metric_ids["assets"], 1562.1, 1623.9, "billions"))

    # Noise assets for other years
    for yr, assets in ((2006, 1498.0), (2008, 1660.5)):
        fv_rows.append((period_ids_jpm[yr], metric_ids["assets"], assets, assets + 40, "billions"))

    # Liabilities (irrelevant but adds realism)
    for yr, liab in ((2006, 1380.0), (2007, 1438.9), (2008, 1510.2)):
        fv_rows.append((period_ids_jpm[yr], metric_ids["liabilities"], liab, liab + 30, "billions"))

    cur.executemany(
        """
        INSERT INTO FinancialValues (period_id, metric_id, reported, pro_forma, unit)
        VALUES (?, ?, ?, ?, ?);
        """,
        fv_rows,
    )

    # ---------------------------------------------------------------
    # 5️⃣  Populate other firms (pure distraction)
    # ---------------------------------------------------------------
    def random_conduits(firm_name: str, n: int):
        fid = firm_ids[firm_name]
        for i in range(n):
            cname = f"{firm_name.split()[0]}-C{i+1}"
            t_id = random.choice(list(ctype_ids.values()))
            sponsor = random.choice(["self", "third-party"])
            yield (fid, t_id, cname, sponsor)

    cur.executemany(
        "INSERT INTO Conduits (firm_id, type_id, name, sponsor_type) VALUES (?, ?, ?, ?);",
        list(random_conduits("Acme Bank", 5)) + list(random_conduits("Globex Capital", 3)),
    )

    # ---------------------------------------------------------------
    # 6️⃣  Commit & close
    # ---------------------------------------------------------------
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed version).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    build_database(db_path)
    print(f"Augmented synthetic DB successfully created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
