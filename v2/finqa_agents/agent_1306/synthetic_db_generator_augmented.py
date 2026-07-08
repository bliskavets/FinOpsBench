import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic *augmented* finance database generator
# ---------------------------------------------------------------------------
# The goal of this augmented generator is to build a database that contains the
# information required to answer the question, but spreads that information
# across multiple tables with additional (distracting) tables and rows.  The
# core data that matters is the weighted-average common shares outstanding for
# *diluted* computations for the fiscal years 2013 and 2014.  All other tables
# and rows exist only to increase the search space and make the environment
# harder for automated agents.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Data definitions (source values pulled from original scenario)
# ---------------------------------------------------------------------------
YEARS: List[Tuple[int, str]] = [
    (2011, "Pre-adoption year"),
    (2012, "Pre-adoption year"),
    (2013, "Transition year"),
    (2014, "Transition year"),
    (2015, "First post-adoption year"),
    (2016, "Forecast " ),
]

SHARE_TYPES: List[Tuple[str, str]] = [
    ("BASIC", "Weighted-average common shares outstanding – basic computations"),
    ("DILUTED", "Weighted-average common shares outstanding – diluted computations"),
    ("ANTIDILUTIVE", "Anti-dilutive equity awards excluded from diluted EPS"),
]

#               year  type       shares (millions)
WEIGHTED_AVG_DATA: List[Tuple[int, str, float]] = [
    # Basic EPS denominator
    (2011, "BASIC", 330.1),
    (2012, "BASIC", 325.4),
    (2013, "BASIC", 320.9),  # from scenario table
    (2014, "BASIC", 316.8),  # from scenario table
    (2015, "BASIC", 310.3),  # from scenario table
    (2016, "BASIC", 308.7),

    # Diluted EPS denominator – THESE are the numbers we need!
    (2011, "DILUTED", 334.6),
    (2012, "DILUTED", 330.2),
    (2013, "DILUTED", 326.5),  # ← relevant value (old)
    (2014, "DILUTED", 322.4),  # ← relevant value (new)
    (2015, "DILUTED", 314.7),
    (2016, "DILUTED", 312.9),

    # Anti-dilutive awards (not used for the answer)
    (2013, "ANTIDILUTIVE", 2.4),
    (2014, "ANTIDILUTIVE", 0.0),
    (2015, "ANTIDILUTIVE", 0.0),
]

# Additional distracting data – historical closing prices by year
SHARE_PRICES: List[Tuple[int, float]] = [
    (2011, 48.73),
    (2012, 52.10),
    (2013, 61.45),
    (2014, 74.32),
    (2015, 68.27),
    (2016, 79.88),
]

# Fake equity award information (another distraction)
EQUITY_AWARDS: List[Tuple[int, int, float]] = [
    # year, number_of_awards (000s), weighted_avg_strike
    (2013, 5120, 55.20),
    (2014, 4980, 58.60),
    (2015, 4725, 62.10),
]

# ---------------------------------------------------------------------------
# Database builder helpers
# ---------------------------------------------------------------------------

def build_db(db_path: Path):
    """Create an *augmented* SQLite database with several related tables.

    Parameters
    ----------
    db_path : pathlib.Path
        Destination path for the SQLite database file.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Always start from a clean slate in case this script is rerun.
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS equity_awards;
        DROP TABLE IF EXISTS share_prices;
        DROP TABLE IF EXISTS weighted_avg_shares;
        DROP TABLE IF EXISTS share_types;
        DROP TABLE IF EXISTS years;
        """
    )

    # Core dimension tables
    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL,
            notes TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE share_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    # Fact table for weighted-average shares outstanding
    cur.execute(
        """
        CREATE TABLE weighted_avg_shares (
            year_id INTEGER NOT NULL,
            share_type_id INTEGER NOT NULL,
            shares_millions REAL NOT NULL,
            PRIMARY KEY (year_id, share_type_id),
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (share_type_id) REFERENCES share_types(id)
        );
        """
    )

    # Additional *distracting* tables
    cur.execute(
        """
        CREATE TABLE share_prices (
            year_id INTEGER PRIMARY KEY,
            closing_price REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE equity_awards (
            year_id INTEGER PRIMARY KEY,
            award_count_thousands INTEGER NOT NULL,
            weighted_avg_strike REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    # Populate dimension tables first ----------------------------------------------------
    cur.executemany(
        "INSERT INTO years (fiscal_year, notes) VALUES (?, ?);",
        YEARS,
    )

    cur.executemany(
        "INSERT INTO share_types (code, description) VALUES (?, ?);",
        SHARE_TYPES,
    )

    # Helper maps to translate natural keys → surrogate keys
    cur.execute("SELECT id, fiscal_year FROM years;")
    year_map = {year: id_ for id_, year in cur.fetchall()}

    cur.execute("SELECT id, code FROM share_types;")
    type_map = {code: id_ for id_, code in cur.fetchall()}

    # Populate fact table ----------------------------------------------------------------
    weighted_rows = [
        (year_map[year], type_map[type_code], shares)
        for year, type_code, shares in WEIGHTED_AVG_DATA
    ]
    cur.executemany(
        "INSERT INTO weighted_avg_shares (year_id, share_type_id, shares_millions) VALUES (?, ?, ?);",
        weighted_rows,
    )

    # Populate distracting tables ---------------------------------------------------------
    price_rows = [(year_map[year], price) for year, price in SHARE_PRICES]
    cur.executemany(
        "INSERT INTO share_prices (year_id, closing_price) VALUES (?, ?);",
        price_rows,
    )

    award_rows = [
        (year_map[year], count, strike) for year, count, strike in EQUITY_AWARDS
    ]
    cur.executemany(
        "INSERT INTO equity_awards (year_id, award_count_thousands, weighted_avg_strike) VALUES (?, ?, ?);",
        award_rows,
    )

    # Commit and clean up -----------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
