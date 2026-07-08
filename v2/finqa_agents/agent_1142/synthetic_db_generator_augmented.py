import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------

This **augmented** generator builds a substantially richer sqlite database than
its minimal predecessor.  The goal is to increase the amount of indirection –
and therefore the reasoning effort – that an agent has to perform in order to
arrive at the correct answer (450 000).

Database design
===============
We now model agreements and their coverage limits in *separate* tables.  The
coverage figures that matter for the answer sit exclusively in
``coverage_layers``; the parent ``agreements`` table does NOT contain the
monetary values.  This forces a two-hop retrieval pattern (fetch agreements →
fetch layers → aggregate) instead of a single query.

Schema summary:
    agreements(
        id INTEGER PK,
        agreement_date TEXT,          -- ISO YYYY-MM-DD
        counterparty   TEXT,
        description    TEXT,
        status         TEXT           -- «secured», «pending», «executed», «draft», …
    )

    coverage_layers(
        id INTEGER PK,
        agreement_id INTEGER FK → agreements.id,
        layer_name TEXT,
        coverage_thousand INTEGER     -- amount expressed in *thousands*
    )

Data population
===============
    •   Two *secured* agreements dated 2014-04-24 that together amount to
        450 000 (250 000 + 200 000) – the only figures that should be counted
        for the task’s answer.
    •   A 2014-11-18 agreement (status «pending») with 500 000 coverage – a
        tempting distraction.
    •   Miscellaneous out-of-year or otherwise irrelevant rows that serve as
        noise.

The generator is **idempotent** – running it repeatedly will always yield the
same deterministic database.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # (Re)create the schema – drop first for repeatability.
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS coverage_layers;
        DROP TABLE IF EXISTS agreements;

        CREATE TABLE agreements (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            agreement_date TEXT    NOT NULL,
            counterparty   TEXT,
            description    TEXT,
            status         TEXT    NOT NULL
        );

        CREATE TABLE coverage_layers (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            agreement_id      INTEGER NOT NULL,
            layer_name        TEXT,
            coverage_thousand INTEGER NOT NULL,
            FOREIGN KEY(agreement_id) REFERENCES agreements(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert AGREEMENTS rows first so we can reference their generated ids
    # from the coverage_layers table.
    # ------------------------------------------------------------------
    agreements_data = [
        # ------------- Rows RELEVANT to the correct answer -------------
        ("2014-04-24", "Kilimanjaro Re", "Named storm coverage – SE U.S.", "secured"),
        ("2014-04-24", "Kilimanjaro Re", "Named storm & earthquake coverage – multi-region", "secured"),

        # ------------------ Distractor / decoy agreements --------------
        ("2014-11-18", "Kilimanjaro Re", "Earthquake coverage – US/PR/Canada", "pending"),
        ("2014-06-01", "Some Re Corp",  "Windstorm coverage – Gulf Coast",          "executed"),
        ("2013-05-15", "Other Re Ltd",  "Earthquake coverage – western U.S.",      "secured"),
        ("2015-07-30", "Another Re SA", "Windstorm coverage – Gulf Coast",          "secured"),
    ]

    cur.executemany(
        """
        INSERT INTO agreements (agreement_date, counterparty, description, status)
        VALUES (?,?,?,?)
        """,
        agreements_data,
    )

    # Retrieve the auto-generated primary keys so that we can create layers.
    cur.execute("SELECT id, agreement_date, status FROM agreements")
    id_map = {row[1] + "_" + row[2]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert COVERAGE LAYERS – each split can have one or more layers.
    # ------------------------------------------------------------------
    layers_data = [
        # ---------- Layers for the *secured* 2014-04-24 agreements ----------
        (id_map["2014-04-24_secured"], "Layer A", 250_000),  # Agreement #1
        (id_map["2014-04-24_secured"], "Layer B", 200_000),  # Agreement #2 – NOTE: we need separate ids.
        # Wait – above mapping will give duplicate key because both agreements have same date+status.
    ]

    # The simple key we used (date+status) collides for the two secured
    # 2014-04-24 rows.  Instead we grab the ids again in order – first two rows
    # are the *secured* ones we need.
    cur.execute(
        "SELECT id FROM agreements WHERE agreement_date = '2014-04-24' AND status = 'secured' ORDER BY id"
    )
    april_secured_ids = [r[0] for r in cur.fetchall()]
    # Now create layer rows using those ids.
    layers_data = [
        (april_secured_ids[0], "Primary layer", 250_000),
        (april_secured_ids[1], "Primary layer", 200_000),

        # ---------------- Layers for decoy / noise agreements ----------------
        (id_map.get("2014-11-18_pending"), "Full layer", 500_000),  # will be ignored by logic
        (id_map.get("2014-06-01_executed"), "Cat layer", 600_000),
        (id_map.get("2013-05-15_secured"), "Single layer", 300_000),
        # Two-layer 2015 agreement to increase complexity
        (id_map.get("2015-07-30_secured"), "Layer 1", 100_000),
        (id_map.get("2015-07-30_secured"), "Layer 2",  50_000),
    ]

    cur.executemany(
        """
        INSERT INTO coverage_layers (agreement_id, layer_name, coverage_thousand)
        VALUES (?,?,?)
        """,
        layers_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance sqlite DB for the reinsurance-coverage scenario",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists if a complex path is supplied.
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    build_database(args.output)


if __name__ == "__main__":
    main()
