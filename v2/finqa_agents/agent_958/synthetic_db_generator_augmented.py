import argparse
import sqlite3
from pathlib import Path
from typing import Dict

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an augmented, more complex SQLite database that contains market index
values split across multiple related tables as well as a handful of completely
irrelevant tables meant to distract naïve agents.

Schema
======
indices
    id            INTEGER  PRIMARY KEY
    name          TEXT UNIQUE NOT NULL            -- e.g. "s&p financial index"
    category      TEXT                             -- e.g. "broad market", "sector"
    inception     INTEGER                          -- first year of calculation

index_yearly_values
    index_id      INTEGER  REFERENCES indices(id)
    date          TEXT     NOT NULL                -- ISO format: YYYY-12-31
    value         REAL     NOT NULL
    PRIMARY KEY (index_id, date)

# Two *irrelevant* tables added for extra noise -----------------------------
index_dividends   (index_id, date, dividend)
macro_indicators  (indicator_name, year, value)

Only the first two tables are necessary for answering the target question, but
all four are created so that the environment is noisier.
"""

# ---------------------------------------------------------------------------
# Ground-truth data (extracted verbatim from the scenario)
# ---------------------------------------------------------------------------
RAW_TABLE: Dict[str, Dict[int, float]] = {
    "jpmorgan chase":      {2010: 100.00, 2011: 80.03, 2012: 108.98, 2013: 148.98, 2014: 163.71, 2015: 177.40},
    "kbw bank index":      {2010: 100.00, 2011: 76.82, 2012: 102.19, 2013: 140.77, 2014: 153.96, 2015: 154.71},
    "s&p financial index": {2010: 100.00, 2011: 82.94, 2012: 106.78, 2013: 144.79, 2014: 166.76, 2015: 164.15},
    "s&p 500 index":       {2010: 100.00, 2011: 102.11, 2012: 118.44, 2013: 156.78, 2014: 178.22, 2015: 180.67},
}

# We will augment the DB with some *decoy* indices so the agent cannot just
# assume that every row corresponds to the four real indices.
DECOY_INDICES = {
    "dow jones utilities":      "utilities",
    "russell 2000 growth":      "broad market",
    "msci emerging markets":    "international",
}

# Years to create synthetic / noisy data for (inclusive)
AUGMENTED_YEARS = list(range(2005, 2021))  # 2005-2020


def _generate_placeholder_value(start_val: float, years_after_2010: int) -> float:
    """Create a deterministic placeholder price so tests are reproducible."""
    # A simple linear growth/decline formula – not meant to be realistic.
    return round(start_val * (1 + 0.04 * years_after_2010), 2)


def build_db(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Drop tables if they exist to make the script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS macro_indicators;
        DROP TABLE IF EXISTS index_dividends;
        DROP TABLE IF EXISTS index_yearly_values;
        DROP TABLE IF EXISTS indices;
        """
    )

    # ---------------------------------------------------------------------
    # Create core tables
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE indices (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL,
            category  TEXT,
            inception INTEGER
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE index_yearly_values (
            index_id  INTEGER NOT NULL,
            date      TEXT NOT NULL,            -- YYYY-12-31
            value     REAL NOT NULL,
            PRIMARY KEY (index_id, date),
            FOREIGN KEY (index_id) REFERENCES indices(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # *Noise* tables (never used by the correct plan)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE index_dividends (
            index_id  INTEGER,
            date      TEXT,
            dividend  REAL,
            FOREIGN KEY (index_id) REFERENCES indices(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE macro_indicators (
            indicator_name TEXT,
            year           INTEGER,
            value          REAL,
            PRIMARY KEY (indicator_name, year)
        )
        """
    )

    # ------------------------------------------------------------------
    # Insert rows into `indices`
    # ------------------------------------------------------------------
    all_indices = {**RAW_TABLE, **DECOY_INDICES}
    for name, meta in all_indices.items():
        if isinstance(meta, dict):
            # real indices – we do not have category, set generic
            category = "sector" if "financial" in name else "broad market"
        else:
            category = meta  # decoy category string
        inception_year = 1980  # placeholder
        cur.execute(
            "INSERT INTO indices (name, category, inception) VALUES (?, ?, ?)",
            (name.lower(), category, inception_year),
        )

    # Map index name -> id for FK inserts
    cur.execute("SELECT id, name FROM indices")
    id_lookup = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert rows into `index_yearly_values`
    # ------------------------------------------------------------------
    rows_to_insert = []

    for index_name, yearly_data in RAW_TABLE.items():
        idx_id = id_lookup[index_name]
        # First insert ground-truth rows exactly as given
        for year, value in yearly_data.items():
            rows_to_insert.append((idx_id, f"{year}-12-31", value))
        # Then extend with synthetic noisy years outside 2010-2015
        baseline = yearly_data[2010]
        for year in AUGMENTED_YEARS:
            if year in yearly_data:
                continue  # already inserted
            synthetic_val = _generate_placeholder_value(baseline, year - 2010)
            rows_to_insert.append((idx_id, f"{year}-12-31", synthetic_val))

    # Decoy indices get fully synthetic data for all years
    for index_name in DECOY_INDICES.keys():
        idx_id = id_lookup[index_name]
        for year in AUGMENTED_YEARS:
            synthetic_val = _generate_placeholder_value(100.0, year - 2010)
            rows_to_insert.append((idx_id, f"{year}-12-31", synthetic_val))

    cur.executemany(
        "INSERT INTO index_yearly_values (index_id, date, value) VALUES (?, ?, ?)",
        rows_to_insert,
    )

    # ------------------------------------------------------------------
    # Fill irrelevant tables with dummy content
    # ------------------------------------------------------------------
    for idx_id in id_lookup.values():
        # one arbitrary dividend record per index per year
        for year in AUGMENTED_YEARS:
            cur.execute(
                "INSERT INTO index_dividends (index_id, date, dividend) VALUES (?, ?, ?)",
                (idx_id, f"{year}-12-31", round(1.0 + 0.01 * (year - 2010), 2)),
            )

    # macro indicators – GDP growth, CPI etc. (totally irrelevant)
    for year in AUGMENTED_YEARS:
        cur.execute(
            "INSERT INTO macro_indicators VALUES (?, ?, ?)",
            ("gdp_growth", year, 2.0 + 0.1 * (year % 5)),
        )
        cur.execute(
            "INSERT INTO macro_indicators VALUES (?, ?, ?)",
            ("cpi", year, 100 + 2 * (year - 2005)),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    build_db(Path(args.output))


if __name__ == "__main__":
    main()
