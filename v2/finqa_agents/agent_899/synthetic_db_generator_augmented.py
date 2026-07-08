import argparse
import sqlite3
from pathlib import Path
from random import uniform, seed

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an augmented ‑ and intentionally noisier ‑ SQLite database that
captures effective tax-rate metrics across multiple, normalized tables.
The goal is to lengthen the reasoning path required to retrieve the two
specific 2017 tax-rate values (U.S. GAAP vs. adjusted non-GAAP) while
populating the DB with many distracting, yet realistic-looking rows.

Schema (ER-style):

    years                metrics                    metric_rates
    -----                -------                    ------------
    id  PK               id  PK                     id          PK
    year  UNIQUE         metric_name   TEXT         metric_id   FK → metrics.id
                        category      TEXT         year_id     FK → years.id
                                                  rate         REAL
                                                  framework    TEXT  (e.g. IFRS/USGAAP/NON-GAAP)

The separation of year and metric dimension forces an extra join and
adds room for unrelated data (different frameworks, categories, etc.).
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

SCHEMA_SQL = [
    """
    CREATE TABLE IF NOT EXISTS years (
        id     INTEGER PRIMARY KEY AUTOINCREMENT,
        year   INTEGER NOT NULL UNIQUE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS metrics (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        metric_name  TEXT    NOT NULL,
        category     TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS metric_rates (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        metric_id   INTEGER NOT NULL,
        year_id     INTEGER NOT NULL,
        rate        REAL    NOT NULL,
        framework   TEXT,
        FOREIGN KEY(metric_id) REFERENCES metrics(id),
        FOREIGN KEY(year_id)  REFERENCES years(id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_metric_rates_metric_year
        ON metric_rates(metric_id, year_id);
    """,
]

# ----------------------------------------------------------------------------
# Deterministic noise generation helpers
# ----------------------------------------------------------------------------
seed(42)

NOISE_METRICS = [
    ("consolidated effective tax rate", "tax"),
    ("non-gaap gaap synergy metric", "tax"),
    ("effective tax rate – continuing ops (local gaap)", "tax"),
    ("income before tax margin", "profitability"),
    ("return on tangible equity", "returns"),
]

# Years we will populate (2015-2019)
YEARS = [2015, 2016, 2017, 2018, 2019]

# Target metrics that are crucial for answering the question
TARGET_METRICS = [
    ("u.s. gaap effective tax rate from continuing operations", "tax"),
    ("adjusted effective income tax rate 2014 non-gaap", "tax"),
]

# Explicit rates for target metrics (year → rate)
TARGET_RATES = {
    "u.s. gaap effective tax rate from continuing operations": {
        2015: 25.9,
        2016: 30.8,
        2017: 40.1,
    },
    "adjusted effective income tax rate 2014 non-gaap": {
        2015: 32.3,
        2016: 31.6,
        2017: 30.8,
    },
}

# Framework assignment helper
FRAMEWORK_BY_METRIC = {
    "u.s. gaap effective tax rate from continuing operations": "US GAAP",
    "adjusted effective income tax rate 2014 non-gaap": "NON-GAAP",
}


def _populate_years(cur):
    for yr in YEARS:
        cur.execute("INSERT OR IGNORE INTO years(year) VALUES (?);", (yr,))


def _populate_metrics(cur):
    for metric_name, cat in TARGET_METRICS + NOISE_METRICS:
        cur.execute(
            "INSERT OR IGNORE INTO metrics(metric_name, category) VALUES (?, ?);",
            (metric_name, cat),
        )


def _get_year_id(cur, year: int) -> int:
    row = cur.execute("SELECT id FROM years WHERE year = ?;", (year,)).fetchone()
    return row[0]


def _get_metric_id(cur, metric_name: str) -> int:
    row = cur.execute(
        "SELECT id FROM metrics WHERE metric_name = ?;", (metric_name,)
    ).fetchone()
    return row[0]


def _populate_metric_rates(cur):
    # Insert the rates we *care* about first (ground-truth)
    for metric_name, rates_by_year in TARGET_RATES.items():
        m_id = _get_metric_id(cur, metric_name)
        for year, rate in rates_by_year.items():
            y_id = _get_year_id(cur, year)
            cur.execute(
                """
                INSERT INTO metric_rates (metric_id, year_id, rate, framework)
                VALUES (?, ?, ?, ?);
                """,
                (m_id, y_id, rate, FRAMEWORK_BY_METRIC[metric_name]),
            )

    # Insert noise rows: random rates for every (noise_metric, year) pair
    for metric_name, _ in NOISE_METRICS:
        m_id = _get_metric_id(cur, metric_name)
        for year in YEARS:
            y_id = _get_year_id(cur, year)
            # Uniform random percentage between 10% and 60%
            random_rate = round(uniform(10.0, 60.0), 1)
            cur.execute(
                "INSERT INTO metric_rates (metric_id, year_id, rate, framework) VALUES (?, ?, ?, ?);",
                (m_id, y_id, random_rate, "US GAAP" if "gaap" in metric_name.lower() else "IFRS"),
            )


def build_database(db_path: Path):
    """Create/overwrite the SQLite DB with the augmented schema and data."""
    if db_path.exists():
        db_path.unlink()  # start fresh every time for reproducibility

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        # Create schema
        for stmt in SCHEMA_SQL:
            cur.execute(stmt)

        # Populate dimension tables
        _populate_years(cur)
        _populate_metrics(cur)

        # Populate fact table with both target and noisy rows
        _populate_metric_rates(cur)

        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path to save the DB.")
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    build_database(db_path)
    print(f"Augmented database created at {db_path}")


if __name__ == "__main__":
    main()
