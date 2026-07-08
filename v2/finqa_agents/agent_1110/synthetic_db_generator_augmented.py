import argparse
import os
import random
import sqlite3

# -----------------------------------------------------------------------------
# Augmented synthetic database generator
# -----------------------------------------------------------------------------
# Compared with the basic version, this generator produces a richer relational
# model (multiple tables, aliases, foreign-key relations, dummy years, noisy
# metrics, etc.) so that retrieving the two values required for the task
# becomes a multi-hop operation.  The *correct* data for 2003 remain embedded
# so that the right answer is still derivable.
# -----------------------------------------------------------------------------

DEFAULT_DB_NAME = "synthetic_finance.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE years (
    year_id INTEGER PRIMARY KEY AUTOINCREMENT,
    year    INTEGER NOT NULL UNIQUE
);

CREATE TABLE metrics (
    metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT    NOT NULL UNIQUE,
    category  TEXT
);

-- To complicate name resolution we provide a lookup table for synonyms.
CREATE TABLE metric_aliases (
    alias_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_id  INTEGER NOT NULL,
    alias      TEXT    NOT NULL,
    FOREIGN KEY (metric_id) REFERENCES metrics (metric_id)
);

-- Fact table with the actual numeric values.
CREATE TABLE financial_values (
    value_id INTEGER PRIMARY KEY AUTOINCREMENT,
    year_id  INTEGER NOT NULL,
    metric_id INTEGER NOT NULL,
    value    REAL    NOT NULL,
    FOREIGN KEY (year_id)  REFERENCES years   (year_id),
    FOREIGN KEY (metric_id) REFERENCES metrics (metric_id)
);
"""

# -----------------------------------------------------------------------------
# Canonical metrics and a handful of distractors
# -----------------------------------------------------------------------------
METRICS_CORE = [
    ("loan and lease receivables",          "credit"),
    ("average loan and lease receivables",  "credit"),
    ("automobile origination volume",       "auto"),
    ("automobile market share",             "auto"),
    ("30+ day delinquency rate",            "credit_quality"),
    ("net charge-off ratio",                "credit_quality"),
    ("overhead ratio",                      "efficiency"),
]

METRICS_DISTRACTOR = [
    ("total deposits",         "liquidity"),
    ("net interest income",    "income"),
    ("noninterest revenue",    "income"),
    ("operating expense",      "expense"),
    ("operating revenue",      "income"),
    ("employee headcount",     "operations"),
]

ALL_METRICS = METRICS_CORE + METRICS_DISTRACTOR

# Aliases map (alias -> canonical metric name)
ALIASES = {
    "average loans and leases":          "average loan and lease receivables",
    "avg loan & lease receivables":     "average loan and lease receivables",
    "auto origination volume":          "automobile origination volume",
}

# -----------------------------------------------------------------------------
# Ground-truth figures for 2003 and 2002 (needed for the ratio).
# Values are in billions except where obvious ratios/percentages.
# -----------------------------------------------------------------------------
VALUES_2003 = {
    "loan and lease receivables":          43.2,
    "average loan and lease receivables":  41.7,
    "automobile origination volume":       27.8,
    "automobile market share":             6.1,
    "30+ day delinquency rate":            1.46,
    "net charge-off ratio":                0.41,
    "overhead ratio":                      35.0,
    "total deposits":                      125.0,
    "net interest income":                 1.7,
    "noninterest revenue":                 0.927,
    "operating expense":                   2.4,
    "operating revenue":                   2.6,
    "employee headcount":                  18_500,
}

VALUES_2002 = {
    "loan and lease receivables":          37.4,
    "average loan and lease receivables":  31.7,
    "automobile origination volume":       25.3,
    "automobile market share":             5.7,
    "30+ day delinquency rate":            1.54,
    "net charge-off ratio":                0.51,
    "overhead ratio":                      36.0,
    "total deposits":                      110.0,
    "net interest income":                 1.9,
    "noninterest revenue":                 0.98,
    "operating expense":                   2.24,
    "operating revenue":                   2.85,
    "employee headcount":                  17_800,
}

# Years for extra noise; numbers are randomly synthesised so that they do not
# accidentally encode the correct ratio.
EXTRA_YEARS = [2001, 2004, 2005]

# -----------------------------------------------------------------------------
# Helper routines
# -----------------------------------------------------------------------------

def _insert_and_get_id(cur, table: str, key_col: str, value):
    """INSERT OR IGNORE and then fetch the primary-key id for a simple table."""
    cur.execute(f"INSERT OR IGNORE INTO {table}({key_col}) VALUES (?)", (value,))
    cur.execute(f"SELECT rowid FROM {table} WHERE {key_col} = ?", (value,))
    return cur.fetchone()[0]


def build_database(path: str):
    # Re-create from scratch on every run for determinism
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.executescript(SCHEMA_SQL)

    # ---------------------------------------------------------------------
    # Insert years
    # ---------------------------------------------------------------------
    year_ids = {}
    for yr in [2001, 2002, 2003, 2004, 2005]:
        year_ids[yr] = _insert_and_get_id(cur, "years", "year", yr)

    # ---------------------------------------------------------------------
    # Insert metrics
    # ---------------------------------------------------------------------
    metric_ids = {}
    for name, cat in ALL_METRICS:
        cur.execute(
            "INSERT OR IGNORE INTO metrics(name, category) VALUES (?, ?)",
            (name, cat),
        )
        cur.execute("SELECT metric_id FROM metrics WHERE name = ?", (name,))
        metric_ids[name] = cur.fetchone()[0]

    # Insert aliases to complicate name look-up.
    for alias, canonical in ALIASES.items():
        cur.execute(
            "INSERT OR IGNORE INTO metric_aliases(metric_id, alias) VALUES (?, ?)",
            (metric_ids[canonical], alias.lower()),
        )

    # ---------------------------------------------------------------------
    # Insert facts
    # ---------------------------------------------------------------------
    def _add_values(year: int, values: dict):
        yid = year_ids[year]
        for metric_name, val in values.items():
            mid = metric_ids[metric_name]
            cur.execute(
                "INSERT INTO financial_values(year_id, metric_id, value) VALUES (?,?,?)",
                (yid, mid, float(val)),
            )

    _add_values(2003, VALUES_2003)
    _add_values(2002, VALUES_2002)

    # Extra years with synthetic noise
    random.seed(42)  # Make deterministically noisy
    for year in EXTRA_YEARS:
        noisy_vals = {}
        for name, _ in ALL_METRICS:
            # Generate plausible-scale random numbers.  Critical metrics are
            # randomised too, but the *correct* year (2003) keeps the ground-truth.
            if "ratio" in name or "rate" in name or "share" in name:
                noisy_vals[name] = round(random.uniform(0.3, 8.0), 2)
            else:
                noisy_vals[name] = round(random.uniform(10.0, 150.0), 2)
        _add_values(year, noisy_vals)

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# Entry-point for command-line usage
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default=DEFAULT_DB_NAME, help="Destination *.db file path.")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
