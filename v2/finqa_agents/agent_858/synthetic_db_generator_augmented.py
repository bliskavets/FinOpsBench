import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database than the minimal one produced earlier.  The
aim is to introduce extra structure and additional (irrelevant) data so that
an autonomous agent has to navigate multiple tables – and possibly a few red
herrings – in order to retrieve the two figures that matter for answering the
question:
    "What was the net foreign-exchange rate impact in 2015 (in millions)?"

Schema overview (entity-relationship style):
    risks (risk_id PK, name UNIQUE)
        └───< impacts >─── years (year_id PK, year UNIQUE)
                         └─── impact_types (impact_type_id PK, label UNIQUE)

The `impacts` table holds **one row per (risk, year, impact_type) tuple** with
its associated *amount* (signed integer, millions of USD).  The split across
three dimension tables (`risks`, `years`, `impact_types`) makes querying a bit
more involved than the flat schema of the initial environment.  Further,
plenty of decoy rows are inserted so that an agent cannot trivially locate the
answer by, say, fetching “the only foreign-exchange row”.

All values that are *actually* required for the evaluation originate from the
numerical disclosures in the narrative, namely:
    • foreign exchange rates – 2015 – adverse   =  −254
    • foreign exchange rates – 2015 – positive  =   273
    (And their 2014 counterparts plus other risk categories for completeness.)

Additional random rows (different years/risk_types) are populated in a
reproducible way using `random.seed(42)` so that unit tests remain deterministic.
"""

###############################################################################
# Helpers
###############################################################################

def _exec_script(cur: sqlite3.Cursor, script: str):
    """Execute a multi-statement DDL/DML script."""
    for stmt in script.strip().split(";\n"):
        s = stmt.strip()
        if s:
            cur.execute(s)

###############################################################################
# Database builder
###############################################################################

def build_augmented_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh every time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Create tables
    # ------------------------------------------------------------------
    ddl = """
    CREATE TABLE risks (
        risk_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT NOT NULL UNIQUE
    );

    CREATE TABLE years (
        year_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        year        INTEGER NOT NULL UNIQUE
    );

    CREATE TABLE impact_types (
        impact_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
        label          TEXT NOT NULL UNIQUE              -- 'adverse' or 'positive'
    );

    CREATE TABLE impacts (
        impact_id       INTEGER PRIMARY KEY AUTOINCREMENT,
        risk_id         INTEGER NOT NULL,
        year_id         INTEGER NOT NULL,
        impact_type_id  INTEGER NOT NULL,
        amount          INTEGER NOT NULL,                -- signed, millions USD
        FOREIGN KEY(risk_id)        REFERENCES risks(risk_id),
        FOREIGN KEY(year_id)        REFERENCES years(year_id),
        FOREIGN KEY(impact_type_id) REFERENCES impact_types(impact_type_id),
        UNIQUE(risk_id, year_id, impact_type_id)
    );
    """
    _exec_script(cur, ddl)

    # ------------------------------------------------------------------
    # 2) Dimension tables
    # ------------------------------------------------------------------
    risk_names = [
        "foreign exchange rates",
        "interest rates",
        "commodity prices",
        # Decoys
        "inflation risk",
        "credit spreads",
        "liquidity risk",
    ]
    cur.executemany("INSERT INTO risks(name) VALUES (?)", [(r,) for r in risk_names])

    year_values = [2013, 2014, 2015, 2016]
    cur.executemany("INSERT INTO years(year) VALUES (?)", [(y,) for y in year_values])

    impact_labels = ["adverse", "positive"]
    cur.executemany("INSERT INTO impact_types(label) VALUES (?)", [(l,) for l in impact_labels])

    # Maps for later convenience
    cur.execute("SELECT risk_id, name FROM risks")
    risk_id_map = {name: rid for rid, name in cur.fetchall()}
    cur.execute("SELECT year_id, year FROM years")
    year_id_map = {year: yid for yid, year in cur.fetchall()}
    cur.execute("SELECT impact_type_id, label FROM impact_types")
    itype_id_map = {label: iid for iid, label in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3) FACT table – authoritative figures (from narrative)
    # ------------------------------------------------------------------
    narrative_rows = [
        ("foreign exchange rates", 2015, "adverse", -254),
        ("foreign exchange rates", 2015, "positive", 273),
        ("foreign exchange rates", 2014, "adverse", -164),
        ("foreign exchange rates", 2014, "positive", 173),
        ("interest rates",       2015, "adverse",  -13),
        ("interest rates",       2015, "positive",   9),
        ("interest rates",       2014, "adverse",   -4),
        ("interest rates",       2014, "positive",   3),
        ("commodity prices",     2015, "adverse",   -1),
        ("commodity prices",     2015, "positive",   1),
        ("commodity prices",     2014, "adverse",   -1),
        ("commodity prices",     2014, "positive",   1),
    ]

    fact_rows = [
        (
            risk_id_map[risk],
            year_id_map[year],
            itype_id_map[itype],
            amount,
        )
        for risk, year, itype, amount in narrative_rows
    ]

    cur.executemany(
        """
        INSERT INTO impacts(risk_id, year_id, impact_type_id, amount)
        VALUES (?,?,?,?)
        """,
        fact_rows,
    )

    # ------------------------------------------------------------------
    # 4) Add *decoy* rows to increase search space complexity
    # ------------------------------------------------------------------
    random.seed(42)

    decoy_risks = [r for r in risk_names if r not in {"foreign exchange rates"}]
    decoy_years = [2013, 2016]

    decoy_rows = []
    for risk in decoy_risks:
        for year in decoy_years:
            for itype in impact_labels:
                # generate a random amount: adverse negative, positive positive
                magnitude = random.randint(1, 500)
                amount = -magnitude if itype == "adverse" else magnitude
                decoy_rows.append(
                    (
                        risk_id_map[risk],
                        year_id_map[year],
                        itype_id_map[itype],
                        amount,
                    )
                )

    # A handful of totally irrelevant FX rows (year ≠ 2015) to mislead naive agents
    for year in [2013, 2016]:
        for itype in impact_labels:
            magnitude = random.randint(100, 400)
            amount = -magnitude if itype == "adverse" else magnitude
            decoy_rows.append(
                (
                    risk_id_map["foreign exchange rates"],
                    year_id_map[year],
                    itype_id_map[itype],
                    amount,
                )
            )

    cur.executemany(
        "INSERT INTO impacts(risk_id, year_id, impact_type_id, amount) VALUES (?,?,?,?)",
        decoy_rows,
    )

    conn.commit()
    conn.close()

###############################################################################
# Entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    build_augmented_database(db_path)


if __name__ == "__main__":
    main()
