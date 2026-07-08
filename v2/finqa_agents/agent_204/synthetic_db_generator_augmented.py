import argparse
import sqlite3
from pathlib import Path
import random

#######################################################################
# synthetic_db_generator_augmented.py
# --------------------------------------------------------------------
# This augmented generator builds on the minimal database created in
# step 2.  To increase the level of indirection, distraction and overall
# complexity, we introduce several additional tables and a more granular
# data layout.  Nevertheless, the key data that leads to the correct
# answer (the year-end balances for 2008 and 2009) are still present –
# just hidden among a much larger set of rows and tables.
#######################################################################

# ------------------------------
# Helper utilities
# ------------------------------

def _ensure_dir(path: Path):
    """Create parent directory if it does not yet exist."""
    if not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)


# ------------------------------
# Database builder
# ------------------------------

def create_database(db_path: Path):
    """Create an augmented SQLite database with multiple related tables.

    Tables
    ======
    1. fiscal_years
       Simple dimension table enumerating years held in the DB.

    2. repurchase_reserve_summary
       Holds beginning- and end-of-year reserve balances.

    3. repurchase_reserve_components
       Itemised movements that reconcile beginning to end balance.  This
       includes many rows that are **not** relevant to the question but
       serve to obfuscate the path to the answer.

    4. warranty_relate_summary  (distractor)
       Similar structure to the reserve tables but completely unrelated
       to the actual question.
    """

    _ensure_dir(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Dimension table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            year INTEGER PRIMARY KEY,
            description TEXT
        )
        """
    )

    # Core answer table (same info as earlier but now with extra columns)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_reserve_summary (
            year INTEGER PRIMARY KEY,
            balance_begin INTEGER,
            balance_end INTEGER,
            last_updated TEXT,
            FOREIGN KEY(year) REFERENCES fiscal_years(year)
        )
        """
    )

    # Granular movements table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_reserve_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            component_type TEXT,   -- e.g. 'Additions', 'ChangeInEstimate', etc.
            amount INTEGER,
            FOREIGN KEY(year) REFERENCES fiscal_years(year)
        )
        """
    )

    # A similar-looking but irrelevant table to confuse agents
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS warranty_reserve_summary (
            year INTEGER PRIMARY KEY,
            balance_begin INTEGER,
            balance_end INTEGER,
            note TEXT,
            FOREIGN KEY(year) REFERENCES fiscal_years(year)
        )
        """
    )

    # Populate fiscal years 2006-2011 for noise
    years = list(range(2006, 2012))
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_years (year, description) VALUES (?, ?)",
        [(y, f"Fiscal year {y}") for y in years],
    )

    # Known true balances (in millions) for the key years used in the
    # question.  Other years are randomised to act as distractors.
    known_balances = {
        2006: 50,
        2007: 100,
        2008: 75,   # <- important
        2009: 482,  # <- important
        2010: 400,
        2011: 350,
    }

    for year in years:
        # Generate a somewhat plausible beginning balance.  For the key
        # years we ensure internal consistency; for others we just fake it.
        bal_end = known_balances[year]
        bal_begin = known_balances.get(year - 1, max(bal_end - random.randint(10, 60), 0))

        cur.execute(
            """
            INSERT OR REPLACE INTO repurchase_reserve_summary
                (year, balance_begin, balance_end, last_updated)
            VALUES (?, ?, ?, date('now'))
            """,
            (year, bal_begin, bal_end),
        )

        # Populate granular reconciliation rows.  These are purposely noisy.
        components = [
            (year, 'Additions', random.randint(5, 60)),
            (year, 'ChangeInEstimate', random.randint(20, 500) if year == 2009 else random.randint(5, 100)),
            (year, 'Utilisations', -random.randint(1, 150)),
        ]
        # Occasionally drop in a bogus component to mislead.
        if random.random() < 0.4:
            components.append((year, 'FX_Adjustment', random.randint(-10, 10)))

        cur.executemany(
            """
            INSERT INTO repurchase_reserve_components (year, component_type, amount)
            VALUES (?, ?, ?)
            """,
            components,
        )

        # Populate irrelevant warranty_reserve_summary (distractor)
        cur.execute(
            """
            INSERT OR REPLACE INTO warranty_reserve_summary
                (year, balance_begin, balance_end, note)
            VALUES (?, ?, ?, ?)
            """,
            (
                year,
                random.randint(10, 150),
                random.randint(20, 200),
                'Not pertinent to repurchase reserve',
            ),
        )

    conn.commit()
    conn.close()


# ------------------------------
# Entry-point hook
# ------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)


if __name__ == "__main__":
    main()
