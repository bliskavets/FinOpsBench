import argparse
import sqlite3
import random

"""
Synthetic Database Generator (augmented version)
------------------------------------------------
This generator builds a *richer* SQLite database that still contains the
numbers required to answer the question but hides them inside a more elaborate
schema with additional – mostly irrelevant – information.

Schema overview
===============
1. fiscal_years
   id      INTEGER  PRIMARY KEY
   year    INTEGER  UNIQUE NOT NULL   -- e.g. 2004

2. line_items
   id              INTEGER  PRIMARY KEY
   fiscal_year_id  INTEGER  NOT NULL  -- FK → fiscal_years(id)
   statement       TEXT     NOT NULL  -- e.g. "schedule_iii"
   line_code       TEXT     NOT NULL  -- short machine-friendly identifier
   description     TEXT     NOT NULL  -- human description exactly as found in filings
   amount          INTEGER  NOT NULL  -- value in *thousands* of dollars

   A composite index on (fiscal_year_id, line_code) speeds look-ups.

3. meta_notes  (pure distraction)
   note_id   INTEGER  PRIMARY KEY
   fiscal_year_id  INTEGER NOT NULL
   note_text TEXT

Data strategy
-------------
• All fiscal years from 2000-2008 are inserted.
• For every year, we create a variety of line_items such as revenue,
  operating_expense, interest_expense, etc.
• Only one very specific line per year corresponds to the information that
  matters to the task:  line_code = "additions_dep_amort_exp" AND
  statement  = "schedule_iii".
  – For 2004 the amount is  82 551  (true value)
  – For 2005 the amount is  83 656  (true value)
  – For all other years a random but plausible amount is generated.
• meta_notes are inserted solely to enlarge the database and confuse agents
  that attempt to explore everything.
"""

def build_database(db_path: str):
    random.seed(42)  # deterministic noise

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id   INTEGER PRIMARY KEY,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS line_items (
            id              INTEGER PRIMARY KEY,
            fiscal_year_id  INTEGER NOT NULL,
            statement       TEXT    NOT NULL,
            line_code       TEXT    NOT NULL,
            description     TEXT    NOT NULL,
            amount          INTEGER NOT NULL,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )
    cur.execute("CREATE INDEX IF NOT EXISTS idx_li_year_code ON line_items (fiscal_year_id, line_code);")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS meta_notes (
            note_id         INTEGER PRIMARY KEY,
            fiscal_year_id  INTEGER NOT NULL,
            note_text       TEXT,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate fiscal_years
    # ------------------------------------------------------------------
    years = list(range(2000, 2009))
    cur.executemany("INSERT OR IGNORE INTO fiscal_years (year) VALUES (?);", [(y,) for y in years])

    # Map: year → id for quick insertion below
    cur.execute("SELECT id, year FROM fiscal_years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Helper to add a generic random line item (noise)
    # ------------------------------------------------------------------
    def add_noise_line(year, line_code, description):
        amount = random.randint(10_000, 250_000)
        cur.execute(
            """
            INSERT INTO line_items (fiscal_year_id, statement, line_code, description, amount)
            VALUES (?, 'income_statement', ?, ?, ?);
            """,
            (year_id_map[year], line_code, description, amount),
        )

    # Insert noise + the real target lines
    for yr in years:
        # Several distracting items per year
        add_noise_line(yr, 'total_revenue', f'Total revenue for {yr}')
        add_noise_line(yr, 'operating_expense', f'Operating expenses for {yr}')
        add_noise_line(yr, 'interest_expense', f'Interest expenses for {yr}')

        # The crucial line – only one per year under statement = "schedule_iii"
        if yr == 2004:
            amount = 82_551
        elif yr == 2005:
            amount = 83_656
        else:
            amount = random.randint(60_000, 95_000)  # plausible but irrelevant

        cur.execute(
            """
            INSERT INTO line_items (
                fiscal_year_id, statement, line_code, description, amount
            ) VALUES (
                ?, 'schedule_iii', 'additions_dep_amort_exp',
                'Additions during period – depreciation and amortization expense',
                ?
            );
            """,
            (year_id_map[yr], amount),
        )

        # ------------------------------------------------------------------
        # meta_notes (pure boiler-plate)
        # ------------------------------------------------------------------
        cur.execute(
            "INSERT INTO meta_notes (fiscal_year_id, note_text) VALUES (?, ?);",
            (year_id_map[yr], f"Standard note for fiscal year {yr} (auto-generated)."),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path of the SQLite DB to generate"
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
