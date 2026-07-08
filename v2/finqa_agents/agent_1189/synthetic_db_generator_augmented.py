import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""synthetic_db_generator_augmented.py

This *augmented* DB generator purposefully introduces more relational
complexity and additional (distractor) data compared with the minimal
version generated in ``synthetic_db_generator.py``.

Schema Overview
---------------
1. plans
   - plan_id           INTEGER PRIMARY KEY AUTOINCREMENT
   - plan_name         TEXT            -- human-readable label
   - plan_type         TEXT            -- e.g., 'Defined Benefit', 'OPEB'

2. plan_assets_expected_returns
   - plan_id           INTEGER REFERENCES plans(plan_id)
   - fiscal_year       INTEGER         -- 4-digit year
   - expected_return   INTEGER         -- signed, *millions*
   - PRIMARY KEY (plan_id, fiscal_year)

3. plan_assets_components   (IRRELEVANT noise table)
   - plan_id   INTEGER
   - fiscal_year INTEGER
   - component  TEXT            -- e.g., 'equity', 'fixed_income'
   - pct_alloc  REAL            -- percentage allocation of asset class

4. disclosures (completely superfluous for the question)
   - disclosure_id INTEGER PRIMARY KEY AUTOINCREMENT
   - plan_id      INTEGER
   - fiscal_year  INTEGER
   - note_text    TEXT

The data needed to answer the target question is located in
``plan_assets_expected_returns`` for the *Primary U.S. Pension Plan* with
``plan_id = 1``.  Extra plans & years are inserted to act as red-herrings.
"""

# ---------------------------------------------------------------------------
# Synthetic data to be seeded
# ---------------------------------------------------------------------------

def _plan_rows() -> List[Tuple[str, str]]:
    """Return the rows for the *plans* table (without the PK)."""
    return [
        ("Primary U.S. Pension Plan", "Defined Benefit"),  # id 1
        ("International Subsidiary Pension Plan", "Defined Benefit"),  # id 2
        ("Retiree Medical Plan", "OPEB"),  # id 3 – a red-herring plan
    ]


def _expected_return_rows() -> List[Tuple[int, int, int]]:
    """Return rows for *plan_assets_expected_returns*.

    Each tuple: (plan_id, fiscal_year, expected_return)
    Values are expressed in *millions* and *match* the scenario for plan_id 1.
    """
    rows: List[Tuple[int, int, int]] = []

    # ── Target plan (plan_id = 1) ──────────────────────────────────
    rows += [
        (1, 2011, -972),
        (1, 2012, -970),
        (1, 2013, -1097),
        # Extra non-needed years (distractors)
        (1, 2014, -1105),
        (1, 2015, -1040),
    ]

    # ── International plan (plan_id = 2) – numbers mirror the OPEB section ──
    rows += [
        (2, 2011, -142),
        (2, 2012, -136),
        (2, 2013, -126),
        (2, 2014, -130),
    ]

    # ── Retiree Medical Plan (plan_id = 3) – irrelevant noise ──────────────
    rows += [
        (3, 2012, -35),
        (3, 2013, -50),
        (3, 2014, -48),
    ]
    return rows


def _component_rows() -> List[Tuple[int, int, str, float]]:
    """Generate dummy asset-allocation rows (pure distraction)."""
    components = [
        ("equity", 0.55),
        ("fixed_income", 0.30),
        ("alternatives", 0.10),
        ("cash", 0.05),
    ]

    rows: List[Tuple[int, int, str, float]] = []
    for plan_id in (1, 2, 3):
        for year in (2012, 2013, 2014):
            for comp, pct in components:
                # small noise: tweak the allocation per plan/year/component
                tweak = ((plan_id + year) % 7) * 0.002  # meaningless variation
                rows.append((plan_id, year, comp, round(pct + tweak, 3)))
    return rows


def _disclosure_rows() -> List[Tuple[int, int, str]]:
    """Generate filler disclosure text rows."""
    placeholder = (
        "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
        "Fusce feugiat nisl vel metus pellentesque, vitae aliquam justo porta." 
    )
    rows = []
    for plan_id in (1, 2, 3):
        for year in (2011, 2012, 2013):
            rows.append((plan_id, year, f"{placeholder} (Plan {plan_id}, {year})"))
    return rows

# ---------------------------------------------------------------------------
# DB Construction Helpers
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        DROP TABLE IF EXISTS disclosures;
        DROP TABLE IF EXISTS plan_assets_components;
        DROP TABLE IF EXISTS plan_assets_expected_returns;
        DROP TABLE IF EXISTS plans;

        CREATE TABLE plans (
            plan_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name TEXT NOT NULL UNIQUE,
            plan_type TEXT NOT NULL
        );

        CREATE TABLE plan_assets_expected_returns (
            plan_id         INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            expected_return INTEGER NOT NULL,
            PRIMARY KEY (plan_id, fiscal_year),
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );

        CREATE TABLE plan_assets_components (
            plan_id     INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            component   TEXT NOT NULL,
            pct_alloc   REAL NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );

        CREATE TABLE disclosures (
            disclosure_id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id       INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            note_text     TEXT NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )


def _populate(cur: sqlite3.Cursor) -> None:
    # Insert plans and capture auto-ids
    cur.executemany("INSERT INTO plans (plan_name, plan_type) VALUES (?, ?);", _plan_rows())

    # Insert expected returns
    cur.executemany(
        "INSERT INTO plan_assets_expected_returns (plan_id, fiscal_year, expected_return) VALUES (?, ?, ?);",
        _expected_return_rows(),
    )

    # Insert component allocations (noise)
    cur.executemany(
        "INSERT INTO plan_assets_components (plan_id, fiscal_year, component, pct_alloc) VALUES (?, ?, ?, ?);",
        _component_rows(),
    )

    # Insert disclosures (noise)
    cur.executemany(
        "INSERT INTO disclosures (plan_id, fiscal_year, note_text) VALUES (?, ?, ?);",
        _disclosure_rows(),
    )

# ---------------------------------------------------------------------------
# Public entry-point
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: Path) -> None:
    """Create (or re-create) the augmented SQLite database at *db_path*."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        _populate(cur)
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with additional complexity."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(Path(args.output).expanduser().resolve())


if __name__ == "__main__":
    main()
