import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
This *augmented* database generator creates a richer, more realistic financial
schema.  The answer to the target question (growth in the risk-free rate from
2004 to 2005) is still present, but is now „hidden‟ behind a couple of extra
indirections and a lot more distracting data.

Schema overview
---------------
MetricCatalog
    metric_id      INTEGER  PRIMARY KEY
    metric_name    TEXT UNIQUE                -- human-readable name

MetricAlias
    alias          TEXT PRIMARY KEY           -- alternative spelling
    metric_id      INTEGER  NOT NULL REFERENCES MetricCatalog(metric_id)

YearlyMetric
    year           INTEGER                    -- calendar year
    metric_id      INTEGER REFERENCES MetricCatalog(metric_id)
    value          REAL                       -- stored as a pure number
    PRIMARY KEY (year, metric_id)

Country
    country_code   TEXT PRIMARY KEY           -- e.g. “US”, “DE”… (noise)
    country_name   TEXT

CountryMetric      -- a *red-herring* table that is **not** needed
    country_code   TEXT  REFERENCES Country(country_code)
    year           INTEGER
    metric_id      INTEGER REFERENCES MetricCatalog(metric_id)
    value          REAL
    PRIMARY KEY (country_code, year, metric_id)

The required numbers (risk-free interest rate for 2004 and 2005) live in
`YearlyMetric` under the metric_id that corresponds to
“Risk-Free Interest Rate”.  Many additional metrics, aliases and years are
inserted to increase the search space.
"""

RISK_FREE_RATES = {
    2004: 3.02,
    2005: 4.19,
    2006: 4.60,
}

# Some extra (irrelevant) years & fake data to make the DB denser
EXTRA_YEARS = list(range(1995, 2004)) + [2007, 2008, 2009]

ALL_METRICS = {
    "Risk-Free Interest Rate": RISK_FREE_RATES,
    "Dividend Yield": {2004: 1.35, 2005: 1.85, 2006: 1.41},
    "Expected Volatility": {2004: 27.10, 2005: 28.70, 2006: 26.50},
    "Expected Option Life (years)": {2004: 5.0, 2005: 7.8, 2006: 7.8},
    # Some random additional metrics that are *never* needed
    "Sharpe Ratio": {},
    "Beta": {},
    "Return on Equity": {},
}

# Aliases that map to metric names – only a subset are actually useful
ALIASES = {
    "risk free rate": "Risk-Free Interest Rate",
    "rfr": "Risk-Free Interest Rate",
    "volatility": "Expected Volatility",
    "roe": "Return on Equity",
}

COUNTRIES = {
    "US": "United States",
    "DE": "Germany",
    "JP": "Japan",
    "IN": "India",
}

random.seed(42)  # deterministic noise


def make_dirs(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def build_database(db_path: str):
    make_dirs(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old tables if they exist so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS CountryMetric;
        DROP TABLE IF EXISTS Country;
        DROP TABLE IF EXISTS YearlyMetric;
        DROP TABLE IF EXISTS MetricAlias;
        DROP TABLE IF EXISTS MetricCatalog;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE MetricCatalog(
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE MetricAlias(
            alias      TEXT PRIMARY KEY,
            metric_id  INTEGER NOT NULL REFERENCES MetricCatalog(metric_id)
        );

        CREATE TABLE YearlyMetric(
            year       INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL REFERENCES MetricCatalog(metric_id),
            value      REAL    NOT NULL,
            PRIMARY KEY(year, metric_id)
        );

        CREATE TABLE Country(
            country_code TEXT PRIMARY KEY,
            country_name TEXT NOT NULL
        );

        CREATE TABLE CountryMetric(
            country_code TEXT NOT NULL REFERENCES Country(country_code),
            year         INTEGER NOT NULL,
            metric_id    INTEGER NOT NULL REFERENCES MetricCatalog(metric_id),
            value        REAL    NOT NULL,
            PRIMARY KEY(country_code, year, metric_id)
        );
        """
    )

    # Insert metrics into MetricCatalog and keep mapping to ids
    metric_id_map = {}
    for metric in ALL_METRICS.keys():
        cur.execute("INSERT INTO MetricCatalog(metric_name) VALUES (?)", (metric,))
        metric_id_map[metric] = cur.lastrowid

    # Insert aliases
    for alias, canonical in ALIASES.items():
        cur.execute(
            "INSERT INTO MetricAlias(alias, metric_id) VALUES (?, ?)",
            (alias.lower(), metric_id_map[canonical]),
        )

    # Helper to generate random filler values
    def rnd_value(base: float):
        return round(base * random.uniform(0.8, 1.2) + random.uniform(-0.5, 0.5), 4)

    # Populate YearlyMetric table – real data for declared years and synthetic for others
    for metric_name, year_vals in ALL_METRICS.items():
        m_id = metric_id_map[metric_name]
        # Insert true values first (if any)
        for yr, val in year_vals.items():
            cur.execute(
                "INSERT INTO YearlyMetric(year, metric_id, value) VALUES (?, ?, ?)",
                (yr, m_id, val),
            )
        # Insert filler values for other years
        for yr in EXTRA_YEARS:
            if (yr, m_id) in [(y, m_id) for y in year_vals]:
                continue
            cur.execute(
                "INSERT OR IGNORE INTO YearlyMetric(year, metric_id, value) VALUES (?, ?, ?)",
                (yr, m_id, rnd_value(5.0)),
            )

    # Insert countries
    for code, name in COUNTRIES.items():
        cur.execute("INSERT INTO Country(country_code, country_name) VALUES (?, ?)", (code, name))

    # Insert completely irrelevant CountryMetric rows to distract the agent
    for code in COUNTRIES.keys():
        for metric_id in metric_id_map.values():
            for yr in range(1995, 2010):
                if random.random() < 0.05:  # sparse noise
                    cur.execute(
                        "INSERT INTO CountryMetric(country_code, year, metric_id, value) VALUES (?, ?, ?, ?)",
                        (code, yr, metric_id, rnd_value(10.0)),
                    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be saved.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"[ {datetime.now()} ] Augmented synthetic database written to {args.output}")


if __name__ == "__main__":
    main()