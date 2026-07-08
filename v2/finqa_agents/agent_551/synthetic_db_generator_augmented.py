import argparse
import random
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py
-------------------------------------------------------------
Creates a **richer** SQLite database that models a small slice of
financial-market information.  The schema is intentionally more
normalized than in the initial version so that an answering agent has
to perform extra joins / indirections:

Tables
======
1. companies
   id INTEGER PRIMARY KEY AUTOINCREMENT
   name TEXT UNIQUE              -- canonical company name
   ticker TEXT                   -- e.g. TFX
   sector TEXT                   -- e.g. Health-Care

2. company_alias
   alias TEXT PRIMARY KEY        -- any alternative spelling
   company_id INTEGER NOT NULL   -- FK → companies(id)

3. stock_performance
   company_id INTEGER NOT NULL   -- FK → companies(id)
   year INTEGER NOT NULL
   index_value REAL NOT NULL     -- cumulative (base 100 @ 2013)
   PRIMARY KEY (company_id, year)

Extras (distractors)
====================
4. dividends
   company_id, year, dividend_per_share

These extra tables/rows are *not* required to answer the target
question but may lure an uninformed agent down a rabbit hole.
-------------------------------------------------------------"""

TELEFLEX_SERIES = {
    2013: 100,
    2014: 124,
    2015: 143,
    2016: 177,
    2017: 275,
    2018: 288,
}

RANDOM_COMPANIES = [
    ("Globex Corporation", "GBX", "Industrials"),
    ("Initech", "INT", "Technology"),
    ("Hooli", "HLI", "Technology"),
    ("Soylent Corp", "SYC", "Consumer Staples"),
    ("Vandelay Industries", "VND", "Materials"),
    ("Stark Industries", "STK", "Industrials"),
    ("Wayne Enterprises", "WYN", "Financials"),
    ("OsCorp", "OSC", "Health Care"),
    ("Wonka Factory", "WNK", "Consumer Discretionary"),
    ("Umbrella Corp", "UMB", "Health Care"),
]

SEED = 42  # deterministic pseudo-randomness


def build_db(db_path: Path) -> None:
    random.seed(SEED)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old schema if present -----------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        DROP TABLE IF EXISTS dividends;
        DROP TABLE IF EXISTS stock_performance;
        DROP TABLE IF EXISTS company_alias;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Create fresh schema ------------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT    NOT NULL UNIQUE,
            ticker TEXT,
            sector TEXT
        );

        CREATE TABLE company_alias (
            alias       TEXT PRIMARY KEY,
            company_id  INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
        );

        CREATE TABLE stock_performance (
            company_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            index_value REAL    NOT NULL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
        );

        -- Distractor table
        CREATE TABLE dividends (
            company_id          INTEGER NOT NULL,
            year                INTEGER NOT NULL,
            dividend_per_share  REAL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
        );
        """
    )

    # Insert Teleflex ---------------------------------------------------------------------------
    cur.execute(
        "INSERT INTO companies (name, ticker, sector) VALUES (?,?,?)",
        ("Teleflex Incorporated", "TFX", "Health Care"),
    )
    teleflex_id = cur.lastrowid

    # Official alias (lower-case without suffix) to force indirection.
    cur.execute(
        "INSERT INTO company_alias (alias, company_id) VALUES (?,?)",
        ("teleflex", teleflex_id),
    )

    # Insert Teleflex performance series.
    cur.executemany(
        "INSERT INTO stock_performance (company_id, year, index_value) VALUES (?,?,?)",
        [(teleflex_id, yr, val) for yr, val in TELEFLEX_SERIES.items()],
    )

    # Insert a handful of random companies & noisy data -----------------------------------------
    for name, ticker, sector in RANDOM_COMPANIES:
        cur.execute(
            "INSERT INTO companies (name, ticker, sector) VALUES (?,?,?)", (name, ticker, sector)
        )
        cid = cur.lastrowid

        # random alias spellings (not necessary but fun)
        alias = name.split()[0].lower()
        cur.execute("INSERT OR IGNORE INTO company_alias (alias, company_id) VALUES (?,?)", (alias, cid))

        base = random.randint(90, 110)
        for yr in range(2013, 2019):
            # create a pseudo-realistic random walk around the base value
            if yr == 2013:
                idx_val = base
            else:
                idx_val = idx_val * random.uniform(0.9, 1.3)
            cur.execute(
                "INSERT INTO stock_performance (company_id, year, index_value) VALUES (?,?,?)",
                (cid, yr, round(idx_val, 2)),
            )

            # Dividend — totally unrelated to the task.
            cur.execute(
                "INSERT INTO dividends (company_id, year, dividend_per_share) VALUES (?,?,?)",
                (cid, yr, round(random.uniform(0.2, 3.0), 2)),
            )

    conn.commit()
    conn.close()


# -------------------------------------------------------------------------------------------------
# Entry-point
# -------------------------------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite file path")
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    build_db(db_path)
    print(f"Augmented synthetic DB written to {db_path.resolve()}")