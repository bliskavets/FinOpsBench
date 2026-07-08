"""synthetic_db_generator_augmented.py – produces a *richer* finance database
that nevertheless contains all the information required to answer the benchmark
question:

    "What was the total BlackRock business segment figures for 2010 and 2011?"

Compared with the minimal version, the augmented one introduces a *multi-table*
normalised schema, a handful of additional (distracting) records and unrelated
entities so that agents have to navigate a less straightforward environment.

Schema (ER-style) ––––––––––––––––––––––––––––––––––––––––––––––––––––––––––––
segments
    id              INTEGER  PK AUTOINCREMENT
    name            TEXT     UNIQUE NOT NULL            -- e.g. "BlackRock"

fiscal_years
    year            INTEGER  PK                         -- 2008, 2009 …
    description     TEXT                                -- free-form label

earnings
    segment_id      INTEGER  FK → segments(id)
    fiscal_year     INTEGER  FK → fiscal_years(year)
    amount_millions INTEGER  NOT NULL                   -- signed whole USD
    PRIMARY KEY (segment_id, fiscal_year)

currencies           (distractor – *unused* by the golden path)
    code            TEXT    PK                          -- "USD", "EUR" …
    multiplier_to_usd REAL   NOT NULL                   -- 1.0 for USD etc.

earnings_fx          (distractor – amounts in foreign currencies)
    segment_id      INTEGER  FK → segments(id)
    fiscal_year     INTEGER  FK → fiscal_years(year)
    currency_code   TEXT    FK → currencies(code)
    amount_native   INTEGER  NOT NULL
    PRIMARY KEY (segment_id, fiscal_year, currency_code)

The "truth" still lives in `earnings` (in USD millions).  The extra tables are
there solely to increase cognitive load.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from random import Random

# ----------------------------------------------------------------------------
# Helper – deterministic pseudo-random generator so that each run creates the
# **same** database (very important for reproducibility in the benchmark).
# ----------------------------------------------------------------------------
_rng = Random(42)


###############################################################################
# Core data the benchmark relies upon – do *not* change these!
###############################################################################
BLACKROCK_2010 = 351  # millions USD
BLACKROCK_2011 = 361  # millions USD


###############################################################################
# Synthetic data population logic
###############################################################################

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS earnings_fx;
        DROP TABLE IF EXISTS currencies;
        DROP TABLE IF EXISTS earnings;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE fiscal_years (
            year        INTEGER PRIMARY KEY,
            description TEXT
        );

        CREATE TABLE earnings (
            segment_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (segment_id, fiscal_year),
            FOREIGN KEY (segment_id)  REFERENCES segments(id),
            FOREIGN KEY (fiscal_year) REFERENCES fiscal_years(year)
        );

        -- Distractor tables --------------------------------------------------
        CREATE TABLE currencies (
            code TEXT PRIMARY KEY,
            multiplier_to_usd REAL NOT NULL
        );

        CREATE TABLE earnings_fx (
            segment_id    INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            currency_code TEXT NOT NULL,
            amount_native INTEGER NOT NULL,
            PRIMARY KEY (segment_id, fiscal_year, currency_code),
            FOREIGN KEY (segment_id)    REFERENCES segments(id),
            FOREIGN KEY (fiscal_year)   REFERENCES fiscal_years(year),
            FOREIGN KEY (currency_code) REFERENCES currencies(code)
        );
        """
    )


def _insert_reference_data(cur: sqlite3.Cursor) -> None:
    # ---------------------------------------------------------------------
    # 1️⃣ Segments ----------------------------------------------------------
    # Include several real ones + plenty of noise.
    # ---------------------------------------------------------------------
    segment_names = [
        "BlackRock",
        "Corporate & Institutional Banking",
        "Asset Management Group",
        "Residential Mortgage Banking",
        "Non-Strategic Assets Portfolio",
        "Wealth Management",
        "Treasury Services",
        "Commercial Lending",
    ]
    cur.executemany("INSERT INTO segments (name) VALUES (?);", [(s,) for s in segment_names])

    # ---------------------------------------------------------------------
    # 2️⃣ Fiscal years (2008-2013) -----------------------------------------
    # ---------------------------------------------------------------------
    years = list(range(2008, 2014))
    cur.executemany(
        "INSERT INTO fiscal_years (year, description) VALUES (?, ?);",
        [(y, f"Fiscal year {y}") for y in years],
    )

    # ---------------------------------------------------------------------
    # 3️⃣ Currencies (distractor) ------------------------------------------
    # ---------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO currencies (code, multiplier_to_usd) VALUES(?, ?);",
        [
            ("USD", 1.0),
            ("EUR", 1.08),
            ("GBP", 1.23),
        ],
    )

    # ---------------------------------------------------------------------
    # 4️⃣ Earnings in USD (ground truth lives here) ------------------------
    # ---------------------------------------------------------------------
    # Fetch mapping name → id for convenience.
    cur.execute("SELECT id, name FROM segments;")
    id_by_name = {name: sid for sid, name in cur.fetchall()}

    rows: list[tuple[int, int, int]] = []  # (segment_id, year, amount)

    for seg_name in segment_names:
        sid = id_by_name[seg_name]
        for yr in years:
            # Provide *some* realistic-ish but ultimately random-ish figures.
            if seg_name == "BlackRock" and yr in (2010, 2011):
                amount = BLACKROCK_2011 if yr == 2011 else BLACKROCK_2010
            else:
                # Randomly pick a figure between -1000 and 2500 (millions)
                amount = _rng.randint(-1000, 2500)
            rows.append((sid, yr, amount))

    cur.executemany(
        "INSERT INTO earnings (segment_id, fiscal_year, amount_millions) VALUES (?, ?, ?);",
        rows,
    )

    # ---------------------------------------------------------------------
    # 5️⃣ earnings_fx – same numbers but converted to foreign currencies.
    #      This *looks* tempting yet is irrelevant for the target answer.
    # ---------------------------------------------------------------------
    fx_rows: list[tuple[int, int, str, int]] = []
    for sid, yr, amount in rows:
        # Convert USD → EUR at a *fake* flat 1.1 multiplier and round.
        amount_eur = int(amount * 0.9)
        fx_rows.append((sid, yr, "EUR", amount_eur))
    cur.executemany(
        "INSERT INTO earnings_fx (segment_id, fiscal_year, currency_code, amount_native) "
        "VALUES (?, ?, ?, ?);",
        fx_rows,
    )


###############################################################################
# Public CLI entry-point
###############################################################################

def build_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_reference_data(cur)

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)
    print(f"Augmented synthetic database created at {db_path}")


if __name__ == "__main__":
    main()
