import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds a more elaborate SQLite database that keeps the information necessary
for answering the question but scatters the data across multiple related
relations and seasons it with additional distracting rows.

Schema
======
1. reinsurance_agreements
   id                INTEGER  PK
   agreement_date    TEXT     ISO date (YYYY-MM-DD)
   agreement_name    TEXT
   is_collateralized INTEGER  (0 / 1)
   counterparty      TEXT

2. agreement_perils
   agreement_id  INTEGER   FK → reinsurance_agreements.id
   peril_type    TEXT      (e.g. "named storm", "earthquake")

3. agreement_regions
   agreement_id  INTEGER   FK
   region        TEXT

4. coverage_layers
   id               INTEGER PK
   agreement_id     INTEGER  FK
   layer_name       TEXT
   coverage_thousand INTEGER  -- amount for the layer, *in thousands*

Only a subset of the 2014 contracts covers “named storm” peril, and the
coverage for each contract may be split over several layers to force an agent
into an extra aggregation step.
"""

# ---------------------------------------------------------------------------
# DATA TO INGEST (*** amounts are expressed in thousands ***)
# ---------------------------------------------------------------------------
AGREEMENTS = [
    # ── 2014 TARGET CONTRACTS (RELEVANT) ───────────────────────────────────
    (1, "2014-04-24", "SE Named Storm Agreement",            1, "Kilimanjaro Re"),
    (2, "2014-04-24", "Multi-region Named Storm & EQ",       1, "Kilimanjaro Re"),
    # ── 2014 NON-TARGET CONTRACTS (DISTRACTION) ────────────────────────────
    (3, "2014-11-18", "Earthquake-Only North America",      1, "Kilimanjaro Re"),
    (4, "2014-06-15", "Property Fire Protection",           1, "SomeOther Re"),
    # ── 2015 CONTRACTS (DISTRACTION) ─────────────────────────
    (5, "2015-12-01", "Named Storm & EQ Layer A",            1, "Kilimanjaro Re"),
    (6, "2015-12-01", "Named Storm & EQ Layer B",            1, "Kilimanjaro Re"),
    # ── 2013 CONTRACT (DISTRACTION) ─────────────────────────
    (7, "2013-01-30", "Legacy Named Storm Cover",           1, "Old Re Co."),
]

PERILS = {
    1: ["named storm"],
    2: ["named storm", "earthquake"],
    3: ["earthquake"],
    4: ["fire"],
    5: ["named storm", "earthquake"],
    6: ["named storm", "earthquake"],
    7: ["named storm"],
}

REGIONS = {
    1: ["southeast usa"],
    2: ["southeast", "mid-atlantic", "northeast", "puerto rico", "british columbia"],
    3: ["united states", "puerto rico", "canada"],
    4: ["midwest usa"],
    5: ["united states", "puerto rico", "canada"],
    6: ["united states", "puerto rico", "canada"],
    7: ["gulf coast"],
}

# Each element: (layer_id, agreement_id, layer_name, coverage_thousand)
# NOTE: we purposefully split agreement #2 into two layers to require SUM()
COVERAGE_LAYERS = [
    # Agreement 1  – single layer
    (1, 1, "Layer-All Perils", 250_000),
    # Agreement 2  – split layers
    (2, 2, "Layer-Named-Storm", 120_000),
    (3, 2, "Layer-EQ",           80_000),  # totals 200,000
    # Agreement 3  – single (but irrelevant) layer
    (4, 3, "Layer-EQ", 500_000),
    # Agreement 4  – fire protection (irrelevant)
    (5, 4, "Layer-Fire", 300_000),
    # Agreements 5 & 6  – 2015 distractions
    (6, 5, "Layer-A-All", 300_000),
    (7, 6, "Layer-B-All", 325_000),
    # Agreement 7 – 2013 distraction
    (8, 7, "Layer-Legacy", 100_000),
]

# ---------------------------------------------------------------------------
# BUILDER ROUTINE
# ---------------------------------------------------------------------------


def build_augmented_db(db_path: Path):
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK checks for clarity (not strictly necessary for this task)
    cur.execute("PRAGMA foreign_keys = ON")

    # 1. reinsurance_agreements ------------------------------------------------
    cur.execute(
        """
        CREATE TABLE reinsurance_agreements (
            id               INTEGER PRIMARY KEY,
            agreement_date   TEXT NOT NULL,
            agreement_name   TEXT NOT NULL,
            is_collateralized INTEGER NOT NULL,
            counterparty     TEXT
        )
        """
    )

    # 2. agreement_perils ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE agreement_perils (
            agreement_id INTEGER,
            peril_type   TEXT,
            FOREIGN KEY (agreement_id) REFERENCES reinsurance_agreements(id)
        )
        """
    )

    # 3. agreement_regions -----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE agreement_regions (
            agreement_id INTEGER,
            region       TEXT,
            FOREIGN KEY (agreement_id) REFERENCES reinsurance_agreements(id)
        )
        """
    )

    # 4. coverage_layers -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE coverage_layers (
            id               INTEGER PRIMARY KEY,
            agreement_id     INTEGER,
            layer_name       TEXT,
            coverage_thousand INTEGER,
            FOREIGN KEY (agreement_id) REFERENCES reinsurance_agreements(id)
        )
        """
    )

    # Insert agreements --------------------------------------------------------
    cur.executemany(
        """
        INSERT INTO reinsurance_agreements
            (id, agreement_date, agreement_name, is_collateralized, counterparty)
        VALUES (?, ?, ?, ?, ?)
        """,
        AGREEMENTS,
    )

    # Insert perils ------------------------------------------------------------
    rows = [(ag_id, peril) for ag_id, perils in PERILS.items() for peril in perils]
    cur.executemany(
        "INSERT INTO agreement_perils (agreement_id, peril_type) VALUES (?, ?)",
        rows,
    )

    # Insert regions -----------------------------------------------------------
    rows = [(ag_id, region) for ag_id, regions in REGIONS.items() for region in regions]
    cur.executemany(
        "INSERT INTO agreement_regions (agreement_id, region) VALUES (?, ?)",
        rows,
    )

    # Insert coverage layers ---------------------------------------------------
    cur.executemany(
        """
        INSERT INTO coverage_layers (id, agreement_id, layer_name, coverage_thousand)
        VALUES (?, ?, ?, ?)
        """,
        COVERAGE_LAYERS,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# MAIN CLI ENTRYPOINT
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
