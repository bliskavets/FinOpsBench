import argparse
import sqlite3
from pathlib import Path
import random
import itertools

"""
This augmented database generator increases the complexity of the original
schema by normalising the capital-ratio information into multiple related
entities and by adding several distracting tables that are NOT required to
answer the target question but will appear useful to a naïve agent.  The
answer is still derivable—but now through more hops (year ➜ year_id,
ratio_code ➜ ratio_type_id ➜ value).
"""

SCHEMA = """
-- Core normalised tables -------------------------------------------------
CREATE TABLE IF NOT EXISTS fiscal_years (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    year  INTEGER NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS ratio_types (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT    NOT NULL UNIQUE,   -- e.g. "tier_1_capital"
    description TEXT
);

CREATE TABLE IF NOT EXISTS capital_ratio_measurements (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    year_id    INTEGER NOT NULL,
    type_id    INTEGER NOT NULL,
    ratio_value REAL   NOT NULL,
    UNIQUE (year_id, type_id),
    FOREIGN KEY (year_id) REFERENCES fiscal_years(id),
    FOREIGN KEY (type_id) REFERENCES ratio_types(id)
);

-- Distractor tables ------------------------------------------------------
CREATE TABLE IF NOT EXISTS macro_indicators (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    year_id     INTEGER NOT NULL,
    indicator   TEXT    NOT NULL,
    value       REAL    NOT NULL,
    FOREIGN KEY (year_id) REFERENCES fiscal_years(id)
);

CREATE TABLE IF NOT EXISTS business_segments (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS segment_profitability (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    segment_id  INTEGER NOT NULL,
    year_id     INTEGER NOT NULL,
    profit_usd  REAL    NOT NULL,
    FOREIGN KEY (segment_id) REFERENCES business_segments(id),
    FOREIGN KEY (year_id) REFERENCES fiscal_years(id)
);
"""

# ---------------------------------------------------------------------------
# Seed data required to answer the question (Tier-1 capital, 2008 & 2009)
# ---------------------------------------------------------------------------
YEARS_of_INTEREST = [2007, 2008, 2009, 2010]  # include extra irrelevant years
RATIO_TYPES = {
    "tier_1_capital": "Tier 1 capital ratio",
    "tier_1_common": "Tier 1 common capital ratio",
    "total_capital": "Total capital (Tier 1 + Tier 2) ratio",
    "leverage": "Leverage ratio",
}

# Actual authoritative values for the task
AUTHORITATIVE_VALUES = {
    (2008, "tier_1_capital"): 11.92,
    (2009, "tier_1_capital"): 11.67,
}

# Plausible but fabricated numbers for everything else to increase noise
random.seed(42)


def _fabricate_ratio_value(year: int, code: str) -> float:
    """Return a pseudo-random but believable ratio value."""
    base = {
        "tier_1_capital": 11.0,
        "tier_1_common": 5.0,
        "total_capital": 15.0,
        "leverage": 6.0,
    }[code]
    # small drift per year
    drift = (year - 2007) * random.uniform(-0.3, 0.3)
    return round(base + drift, 2)


def _insert_years(cursor):
    for yr in YEARS_of_INTEREST:
        cursor.execute("INSERT OR IGNORE INTO fiscal_years(year) VALUES (?);", (yr,))


def _insert_ratio_types(cursor):
    for code, desc in RATIO_TYPES.items():
        cursor.execute(
            "INSERT OR IGNORE INTO ratio_types(code, description) VALUES (?, ?);",
            (code, desc),
        )


def _get_id(cursor, table: str, key_col: str, key_val):
    row = cursor.execute(
        f"SELECT id FROM {table} WHERE {key_col} = ? LIMIT 1", (key_val,)
    ).fetchone()
    if row is None:
        raise RuntimeError(f"No id in {table} where {key_col}={key_val}")
    return row[0]


def _insert_capital_ratios(cursor):
    # Cross-product of years and ratio types
    for year, code in itertools.product(YEARS_of_INTEREST, RATIO_TYPES.keys()):
        year_id = _get_id(cursor, "fiscal_years", "year", year)
        type_id = _get_id(cursor, "ratio_types", "code", code)

        if (year, code) in AUTHORITATIVE_VALUES:
            value = AUTHORITATIVE_VALUES[(year, code)]
        else:
            value = _fabricate_ratio_value(year, code)

        cursor.execute(
            "INSERT OR REPLACE INTO capital_ratio_measurements(year_id, type_id, ratio_value) "
            "VALUES (?, ?, ?);",
            (year_id, type_id, value),
        )


def _insert_distractor_data(cursor):
    # Macro indicators: GDP growth, inflation, etc.
    indicators = ["gdp_growth", "inflation", "unemployment"]
    for year in YEARS_of_INTEREST:
        year_id = _get_id(cursor, "fiscal_years", "year", year)
        for ind in indicators:
            cursor.execute(
                "INSERT OR IGNORE INTO macro_indicators(year_id, indicator, value) VALUES (?, ?, ?);",
                (year_id, ind, random.uniform(-2, 8)),
            )

    # Business segments
    segments = ["Consumer Banking", "Institutional Clients Group", "Corporate/Other"]
    for seg in segments:
        cursor.execute(
            "INSERT OR IGNORE INTO business_segments(name) VALUES (?);", (seg,)
        )

    # Segment profitability
    for year in YEARS_of_INTEREST:
        year_id = _get_id(cursor, "fiscal_years", "year", year)
        for seg in segments:
            seg_id = _get_id(cursor, "business_segments", "name", seg)
            profit = random.uniform(-5_000, 20_000)  # in millions USD
            cursor.execute(
                "INSERT OR IGNORE INTO segment_profitability(segment_id, year_id, profit_usd) "
                "VALUES (?, ?, ?);",
                (seg_id, year_id, profit),
            )


def generate_augmented_database(db_path: Path):
    """Generate the more complex synthetic finance database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create all tables
    cur.executescript(SCHEMA)

    # Populate core look-up tables and data
    _insert_years(cur)
    _insert_ratio_types(cur)
    _insert_capital_ratios(cur)

    # Populate distractor info
    _insert_distractor_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    generate_augmented_database(output_path)
