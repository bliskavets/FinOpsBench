import argparse
import sqlite3
from pathlib import Path

"""Synthetic database generator – AUGMENTED VERSION (step 5)
------------------------------------------------------------
This script builds a *richer* SQLite database that encodes the information
required to calculate the answer, *plus* sizable amounts of plausible but
ultimately irrelevant data meant to increase the reasoning space an agent must
navigate.

Schema overview
===============
1. award_types
   -------------
   id   INTEGER  PRIMARY KEY
   name TEXT     UNIQUE NOT NULL

   A lookup table that enumerates the different equity-compensation award
   categories the fictitious company offers.

2. award_intrinsic_values
   -----------------------
   type_id              INTEGER   REFERENCES award_types(id)
   vesting_year         INTEGER
   intrinsic_value_bln  REAL      -- expressed in *billions* of USD

   Stores, for each award *type* and *year*, the total intrinsic value of awards
   that VESTED in that year.

Data population strategy
========================
• The **target** figures (those needed to answer the question) relate to the
  award type `incentive_and_restricted_units` for the years 2016-2014.
  They are:
      2016 → 0.1  bln
      2015 → 0.2  bln
      2014 → 0.1  bln

• To add complexity, we also insert:
  – Another earlier year (2013 → 0.05 bln) for the SAME award type (noise).
  – Additional award types — `stock_options` and `performance_shares` — each
    populated with their **own** intrinsic values that *look* similar but are
    irrelevant to the query.

Agents must therefore:
  1. Identify the proper *award type* amongst several options,
  2. Retrieve only the three relevant years (ignoring 2013 and other types),
  3. Sum the values.
"""

def build_augmented_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # start fresh every time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --------------------
    # 1. Create the schema
    # --------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE award_types(
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE award_intrinsic_values(
            type_id              INTEGER REFERENCES award_types(id),
            vesting_year         INTEGER,
            intrinsic_value_bln  REAL,
            PRIMARY KEY(type_id, vesting_year)
        );
        """
    )

    # ----------------------
    # 2. Insert lookup data
    # ----------------------
    award_type_rows = [
        (1, "incentive_and_restricted_units"),
        (2, "stock_options"),
        (3, "performance_shares"),
    ]
    cur.executemany("INSERT INTO award_types(id, name) VALUES(?, ?);", award_type_rows)

    # ----------------------------------------
    # 3. Insert intrinsic-value disclosure data
    # ----------------------------------------
    intrinsic_rows = [
        # ── TARGET award type (id=1) ──────────────────────────────────────────
        (1, 2016, 0.1),
        (1, 2015, 0.2),
        (1, 2014, 0.1),
        # Extra noise for same award type
        (1, 2013, 0.05),

        # ── DISTRACTOR award type: stock options (id=2) ─────────────────────
        (2, 2016, 0.1),
        (2, 2015, 0.1),
        (2, 2014, 0.2),

        # ── DISTRACTOR award type: performance shares (id=3) ────────────────
        (3, 2017, 0.3),
        (3, 2016, 0.25),
    ]
    cur.executemany(
        "INSERT INTO award_intrinsic_values(type_id, vesting_year, intrinsic_value_bln) VALUES(?,?,?);",
        intrinsic_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the *augmented* synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
