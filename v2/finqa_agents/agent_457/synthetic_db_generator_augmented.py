import argparse
import sqlite3
from pathlib import Path
from datetime import date
import random

"""
This *augmented* database generator intentionally produces a more
elaborate schema than the minimal one created in
``synthetic_db_generator.py``.  The extra indirection (splitting the
original single table into multiple related tables) and the presence of
many irrelevant rows are meant to increase the search space that an
agent must explore in order to retrieve the information relevant to the
question.

Schema overview (only the parts that will be used by the reference
solution are described in detail):

1. reporting_units
   ----------------
   id          INTEGER  primary-key
   name        TEXT     unique – human-readable label (e.g. "EMEA regional consumer banking")
   region      TEXT     coarse classification (e.g. "EMEA", "APAC", …)

2. goodwill_balances
   -----------------
   id              INTEGER  primary-key
   unit_id         INTEGER  FK → reporting_units(id)
   effective_date  TEXT     ISO-8601 date (YYYY-MM-DD)
   amount_mln      INTEGER  goodwill value **in millions of USD**

3. fair_value_tests
   ----------------
   id                          INTEGER  primary-key
   unit_id                     INTEGER  FK → reporting_units(id)
   test_date                   TEXT     ISO-8601 date
   allocated_book_value_mln    INTEGER  synthetic book value (mostly a distractor)
   fair_value_mln              INTEGER  synthetic fair value expressed in *millions*
   fair_value_percent          REAL     convenience percentage (fair_value / book_value * 100)

The classic single-hop query ("SELECT goodwill, percent FROM …") is no
longer possible; instead one first needs the *unit_id*, then has to
look up the right records in *two* different tables – ideally restricted
to the proper date – before combining the numbers.

Additional noise tables (*economic_scenarios*, *regulatory_events*) are
created to further enlarge the DB but are **never** required to solve
the task.
"""

# ---------------------------------------------------------------------------
# Constants & synthetic source data -----------------------------------------
# ---------------------------------------------------------------------------

REPORTING_UNIT_CORE_ROWS = [
    ("North America Regional Consumer Banking", "NA"),
    ("EMEA Regional Consumer Banking", "EMEA"),
    ("Asia Regional Consumer Banking", "APAC"),
    ("Latin America Regional Consumer Banking", "LATAM"),
    ("Securities and Banking", "GLOBAL"),
    ("Transaction Services", "GLOBAL"),
    ("Brokerage and Asset Management", "GLOBAL"),
    ("Local Consumer Lending 2014Cards", "NA"),
]

# (goodwill mln, fair value percent) as of 2010-12-31
overlay_financials = {
    "North America Regional Consumer Banking": (2518, 170),
    "EMEA Regional Consumer Banking": (338, 168),
    "Asia Regional Consumer Banking": (6045, 344),
    "Latin America Regional Consumer Banking": (1800, 230),
    "Securities and Banking": (9259, 223),
    "Transaction Services": (1567, 1716),
    "Brokerage and Asset Management": (65, 151),
    "Local Consumer Lending 2014Cards": (4560, 121),
}

EFFECTIVE_DATE = "2010-12-31"

# ---------------------------------------------------------------------------
# Helper functions ----------------------------------------------------------
# ---------------------------------------------------------------------------

def _ensure_parent_dir(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)


def _drop_tables(cur):
    cur.executescript(
        """
        DROP TABLE IF EXISTS fair_value_tests;
        DROP TABLE IF EXISTS goodwill_balances;
        DROP TABLE IF EXISTS reporting_units;
        DROP TABLE IF EXISTS economic_scenarios;
        DROP TABLE IF EXISTS regulatory_events;
        """
    )


def _create_schema(cur):
    cur.executescript(
        """
        CREATE TABLE reporting_units (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            region  TEXT NOT NULL
        );

        CREATE TABLE goodwill_balances (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id         INTEGER NOT NULL,
            effective_date  TEXT NOT NULL,
            amount_mln      INTEGER NOT NULL,
            FOREIGN KEY(unit_id) REFERENCES reporting_units(id)
        );

        CREATE TABLE fair_value_tests (
            id                          INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id                     INTEGER NOT NULL,
            test_date                   TEXT NOT NULL,
            allocated_book_value_mln    INTEGER NOT NULL,
            fair_value_mln              INTEGER NOT NULL,
            fair_value_percent          REAL NOT NULL,
            FOREIGN KEY(unit_id) REFERENCES reporting_units(id)
        );

        /* Distraction / noise tables – never needed for the answer */
        CREATE TABLE economic_scenarios (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario    TEXT,
            description TEXT
        );

        CREATE TABLE regulatory_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date  TEXT,
            regulation  TEXT,
            impact_lvl  TEXT
        );
        """
    )


def _populate_core(cur):
    """Insert the rows that are actually relevant (+ some noise)."""
    # 1) reporting_units -----------------------------
    cur.executemany(
        "INSERT INTO reporting_units (name, region) VALUES (?, ?);",
        REPORTING_UNIT_CORE_ROWS,
    )

    # Build helper map: name -> id
    cur.execute("SELECT id, name FROM reporting_units;")
    id_map = {row[1]: row[0] for row in cur.fetchall()}

    # 2) goodwill_balances ---------------------------
    goodwill_rows = [
        (id_map[name], EFFECTIVE_DATE, gw_mln)
        for name, (gw_mln, _) in overlay_financials.items()
    ]

    # add some historical (older) goodwill rows as noise
    for name in overlay_financials:
        goodwill_rows.append(
            (
                id_map[name],
                "2009-12-31",
                int(overlay_financials[name][0] * random.uniform(0.9, 1.1)),
            )
        )

    cur.executemany(
        "INSERT INTO goodwill_balances (unit_id, effective_date, amount_mln) VALUES (?, ?, ?);",
        goodwill_rows,
    )

    # 3) fair_value_tests ----------------------------
    fv_rows = []
    for name, (gw_mln, percent) in overlay_financials.items():
        unit_id = id_map[name]
        allocated_book = gw_mln  # *purely synthetic* – in the real world these differ
        fair_value_mln = allocated_book * percent
        fv_rows.append(
            (
                unit_id,
                EFFECTIVE_DATE,
                allocated_book,
                fair_value_mln,
                percent,
            )
        )
        # add an earlier (irrelevant) test date as noise
        fv_rows.append(
            (
                unit_id,
                "2009-12-31",
                allocated_book,
                int(fair_value_mln * random.uniform(0.85, 1.2)),
                percent + random.randint(-5, 5),
            )
        )

    cur.executemany(
        """
        INSERT INTO fair_value_tests (
            unit_id, test_date, allocated_book_value_mln, fair_value_mln, fair_value_percent
        ) VALUES (?, ?, ?, ?, ?);
        """,
        fv_rows,
    )

    # 4) populate noise tables ---------------------------------------------
    cur.executemany(
        "INSERT INTO economic_scenarios (scenario, description) VALUES (?, ?);",
        [
            ("Baseline", "Management base case projection."),
            ("Adverse", "Mild recession starting 2011."),
            ("Severe", "Global financial crisis repeat."),
        ],
    )

    cur.executemany(
        "INSERT INTO regulatory_events (event_date, regulation, impact_lvl) VALUES (?, ?, ?);",
        [
            ("2010-07-21", "Dodd-Frank Act", "High"),
            ("2009-05-22", "CARD Act", "Medium"),
        ],
    )


# ---------------------------------------------------------------------------
# Public entry point --------------------------------------------------------
# ---------------------------------------------------------------------------

def create_augmented_database(output_path: Path):
    _ensure_parent_dir(output_path)
    if output_path.exists():
        output_path.unlink()

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    _drop_tables(cur)
    _create_schema(cur)
    _populate_core(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination .db file path")
    args = parser.parse_args()

    output_path = Path(args.output).expanduser().resolve()
    create_augmented_database(output_path)
    print(f"Augmented synthetic DB created at {output_path}")


if __name__ == "__main__":
    main()
