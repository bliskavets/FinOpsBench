import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
Augmented synthetic database generator for the finance scenario.

The goal of the *augmented* version is to complicate the data-retrieval path
so that an agent will have to:
  • Resolve regulation aliases  -> obtain the internal `regulation_id`.
  • Join with the yearly impact table to collect the individual numbers.
  • Possibly ignore many distracting (yet realistic) rows.

Schema overview
---------------
1. regulations
   id                INTEGER  PRIMARY KEY
   formal_name       TEXT
   category          TEXT          (e.g. "Consumer-Protection", "Capital", ...)
   enactment_year    INTEGER

2. regulation_aliases
   alias             TEXT     PRIMARY KEY
   regulation_id     INTEGER  REFERENCES regulations(id)

3. financial_impacts
   impact_id         INTEGER  PRIMARY KEY
   regulation_id     INTEGER  REFERENCES regulations(id)
   fiscal_year       INTEGER
   impact_type       TEXT      CHECK(impact_type IN ("negative", "positive"))
   amount_millions   INTEGER   -- always stored as *positive* magnitude

Only two *relevant* rows are required for the question, but we additionally
populate the database with a handful of unrelated regulations and random
impacts so that tool usage / SQL queries cannot blindly pick the first rows.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def build_db(db_path: str):
    """Create (or re-create) the SQLite database at *db_path*."""

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop everything first so we can regenerate deterministically
    cur.executescript(
        """
        DROP TABLE IF EXISTS financial_impacts;
        DROP TABLE IF EXISTS regulation_aliases;
        DROP TABLE IF EXISTS regulations;
        """
    )

    # 1. regulations
    cur.execute(
        """
        CREATE TABLE regulations (
            id              INTEGER PRIMARY KEY,
            formal_name     TEXT      NOT NULL,
            category        TEXT,
            enactment_year  INTEGER
        );
        """
    )

    # 2. regulation_aliases
    cur.execute(
        """
        CREATE TABLE regulation_aliases (
            alias           TEXT PRIMARY KEY,
            regulation_id   INTEGER NOT NULL,
            FOREIGN KEY (regulation_id) REFERENCES regulations(id)
        );
        """
    )

    # 3. financial_impacts
    cur.execute(
        """
        CREATE TABLE financial_impacts (
            impact_id       INTEGER PRIMARY KEY,
            regulation_id   INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            impact_type     TEXT NOT NULL CHECK(impact_type IN ('negative','positive')),
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (regulation_id) REFERENCES regulations(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference data – a few sample regulations
    # ------------------------------------------------------------------
    regulations = [
        #    id  formal_name                                 category                enactment_year
        (1,  "Dodd-Frank Wall Street Reform and Consumer Protection Act", "Consumer-Protection", 2010),
        (2,  "Sarbanes-Oxley Act",                            "Reporting",            2002),
        (3,  "Basel III Capital Requirements",                "Capital",              2013),
        (4,  "Volcker Rule",                                  "Market-Conduct",       2013),
    ]
    cur.executemany(
        "INSERT INTO regulations(id, formal_name, category, enactment_year) VALUES (?,?,?,?);",
        regulations,
    )

    # Aliases – make sure the name used in the *question* maps correctly.
    aliases = [
        ("Dodd-Frank", 1),
        ("Dodd Frank", 1),
        ("SOX", 2),
        ("Sarbanes Oxley", 2),
        ("Basel 3", 3),
        ("Volcker", 4),
    ]
    cur.executemany(
        "INSERT INTO regulation_aliases(alias, regulation_id) VALUES (?,?);",
        aliases,
    )

    # ------------------------------------------------------------------
    # Populate *financial_impacts*
    #    – lots of noise rows + the two required ones for Dodd-Frank.
    # ------------------------------------------------------------------

    rng = random.Random(42)  # deterministic pseudo-randomness

    impact_rows = []

    # 1. Required Dodd-Frank rows (negative impact values)
    impact_rows.extend([
        # impact_id will auto-increment; we supply None
        (None, 1, 2011, "negative", 75),
        (None, 1, 2012, "negative", 314),
    ])

    # 2. Extra rows for noise – random years/amounts/types for other regs
    for reg_id in [2, 3, 4]:
        for yr in range(2009, 2016):
            # Skip a couple of combinations randomly so the dataset is not too systematic
            if rng.random() < 0.35:
                continue

            amount = rng.randint(5, 600)  # millions
            impact_type = rng.choice(["negative", "positive"])
            impact_rows.append((None, reg_id, yr, impact_type, amount))

    cur.executemany(
        """
        INSERT INTO financial_impacts(impact_id, regulation_id, fiscal_year, impact_type, amount_millions)
        VALUES (?,?,?,?,?);
        """,
        impact_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the sqlite DB to generate.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
