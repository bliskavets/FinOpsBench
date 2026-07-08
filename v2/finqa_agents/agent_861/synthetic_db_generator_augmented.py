import argparse
import sqlite3
import random

"""
Synthetic Database Generator (augmented version)
------------------------------------------------
This script builds a richer SQLite database than the minimal one used in the
basic environment.  The schema is deliberately normalised into multiple tables
and also contains additional, irrelevant data intended to increase the
reasoning depth required from the agent.

Core information necessary to answer the target question – the weighted average
basic shares, the incremental dilutive effect and the weighted-average diluted
shares for 2008 – is still present, but it is now stored in a more generic
metric table rather than the single-row, wide table of the basic version.

Additional distracting tables / rows are added to mimic a realistic financial
warehouse and to complicate the search space.  None of the extra data is
required to obtain the correct answer, yet it may appear tempting to an
unsuspecting agent.
Schema
------
    fiscal_years
        year            INTEGER PRIMARY KEY
        comment         TEXT            -- arbitrary text, not required

    share_metrics
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        year            INTEGER         REFERENCES fiscal_years(year)
        metric          TEXT            -- e.g. 'basic', 'diluted', 'dilutive_effect'
        amount          REAL

    share_repurchases           -- irrelevant to the target question
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        year            INTEGER REFERENCES fiscal_years(year)
        shares          REAL            -- millions of shares repurchased
        cost_million_usd REAL

    other_kpis                 -- purely noise
        id              INTEGER PRIMARY KEY AUTOINCREMENT
        year            INTEGER
        kpi_name        TEXT
        kpi_value       REAL
"""

BASIC_DATA = {
    # year : (basic, dilutive_effect, diluted)
    2006: (243.0, 2.4, 245.4),
    2007: (235.5, 2.0, 237.5),
    2008: (227.3, 1.0, 228.3),
}

# Some dummy years to increase noise
DUMMY_YEARS = [2004, 2005, 2009, 2010]


def _create_schema(cur):
    cur.execute("DROP TABLE IF EXISTS other_kpis")
    cur.execute("DROP TABLE IF EXISTS share_repurchases")
    cur.execute("DROP TABLE IF EXISTS share_metrics")
    cur.execute("DROP TABLE IF EXISTS fiscal_years")

    cur.execute(
        """
        CREATE TABLE fiscal_years (
            year        INTEGER PRIMARY KEY,
            comment     TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE share_metrics (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER,
            metric  TEXT,
            amount  REAL,
            FOREIGN KEY(year) REFERENCES fiscal_years(year)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE share_repurchases (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER,
            shares          REAL,
            cost_million_usd REAL,
            FOREIGN KEY(year) REFERENCES fiscal_years(year)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE other_kpis (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER,
            kpi_name    TEXT,
            kpi_value   REAL,
            FOREIGN KEY(year) REFERENCES fiscal_years(year)
        )
        """
    )


def _populate_core_years(cur):
    # Insert both real and dummy years into fiscal_years
    all_years = sorted(set(BASIC_DATA.keys()).union(DUMMY_YEARS))
    for year in all_years:
        comment = random.choice([
            "Year of steady growth",
            "Recession impact year",
            "Expansion into new markets",
            "Share consolidation year",
        ])
        cur.execute("INSERT INTO fiscal_years (year, comment) VALUES (?, ?)", (year, comment))

    # Insert share metrics for the years with real data
    for year, (basic, dilutive_effect, diluted) in BASIC_DATA.items():
        cur.execute(
            "INSERT INTO share_metrics (year, metric, amount) VALUES (?, ?, ?)",
            (year, "basic", basic),
        )
        cur.execute(
            "INSERT INTO share_metrics (year, metric, amount) VALUES (?, ?, ?)",
            (year, "dilutive_effect", dilutive_effect),
        )
        cur.execute(
            "INSERT INTO share_metrics (year, metric, amount) VALUES (?, ?, ?)",
            (year, "diluted", diluted),
        )

    # Insert dummy (irrelevant) share metrics for noise
    for year in DUMMY_YEARS:
        for metric in ["basic", "dilutive_effect", "diluted"]:
            # fabricate plausible but meaningless numbers
            amount = random.uniform(150.0, 300.0)
            cur.execute(
                "INSERT INTO share_metrics (year, metric, amount) VALUES (?,?,?)",
                (year, metric, amount),
            )


def _populate_repurchases(cur):
    # Add some realistic-looking but unnecessary share repurchase data
    for year in BASIC_DATA.keys():
        shares = random.uniform(5.0, 15.0)  # millions
        cost = shares * random.uniform(50.0, 80.0)  # $ millions
        cur.execute(
            "INSERT INTO share_repurchases (year, shares, cost_million_usd) VALUES (?,?,?)",
            (year, round(shares, 2), round(cost, 1)),
        )


def _populate_other_kpis(cur):
    kpis = ["ROIC", "EBITDA_margin", "Capex", "Headcount", "R&D_expense"]
    for year in list(BASIC_DATA.keys()) + DUMMY_YEARS:
        for kpi in kpis:
            value = random.uniform(1.0, 100.0)
            cur.execute(
                "INSERT INTO other_kpis (year, kpi_name, kpi_value) VALUES (?,?,?)",
                (year, kpi, round(value, 2)),
            )


def create_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    _create_schema(cur)
    _populate_core_years(cur)
    _populate_repurchases(cur)
    _populate_other_kpis(cur)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic SQLite database for the financial scenario",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
