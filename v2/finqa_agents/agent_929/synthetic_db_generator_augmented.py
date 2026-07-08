import argparse
import random
import sqlite3

"""
Augmented Synthetic DB Generator (fixed version)
------------------------------------------------
This script builds a more elaborate SQLite database that models operating
results for several business segments, metrics and years.  The schema is
normalised across three core tables (`segments`, `metrics`,
`yearly_financials`) plus an auxiliary `currencies` table that is *not*
needed to answer the question but increases the search space for an agent.

The previous iteration of this generator raised an sqlite3.OperationalError
because it attempted to insert **4 values** into a VALUES-clause that still
contained **5 placeholders**.  The bug is fixed by using a VALUES list with
exactly four placeholders `(?,?,?,?)` everywhere we insert into
`yearly_financials`.
"""

###############################################################################
# Helper functions
###############################################################################

def build_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables & indices."""
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            metric_id    INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL,
            category     TEXT,
            is_summary   INTEGER NOT NULL DEFAULT 0  -- 1 if the metric is an aggregate
        );

        CREATE TABLE IF NOT EXISTS yearly_financials (
            metric_id        INTEGER NOT NULL,
            segment_id       INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            amount_millions  REAL    NOT NULL,
            currency         TEXT    NOT NULL DEFAULT 'USD',
            PRIMARY KEY (metric_id, segment_id, year),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );

        -- Completely irrelevant but adds noise.
        CREATE TABLE IF NOT EXISTS currencies (
            code TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            symbol TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_fin_year   ON yearly_financials(year);
        CREATE INDEX IF NOT EXISTS idx_fin_metric ON yearly_financials(metric_id);
        """
    )


def populate_reference_data(cur: sqlite3.Cursor) -> None:
    """Insert rows into reference tables (segments, metrics, currencies)."""
    # Segments
    segments = [
        (1, "Institutional Client Services"),
        (2, "Asset Management"),
        (3, "Investment Banking"),
        (4, "Consumer & Wealth Management"),
    ]
    cur.executemany("INSERT OR IGNORE INTO segments VALUES (?, ?)", segments)

    # Metrics (only a subset is actually relevant)
    metrics = [
        (1, "fixed income currency and commodities client execution", "Revenue", 0),
        (2, "total net revenues", "Revenue", 1),
        (3, "equities client execution", "Revenue", 0),
        (4, "commissions and fees", "Revenue", 0),
        (5, "securities services", "Revenue", 0),
        (6, "operating expenses", "Expense", 0),
        (7, "pre-tax earnings", "Earnings", 0),
    ]
    cur.executemany("INSERT OR IGNORE INTO metrics VALUES (?,?,?,?)", metrics)

    # Currencies (pure noise)
    currencies = [
        ("USD", "United States Dollar", "$"),
        ("EUR", "Euro", "€"),
        ("JPY", "Japanese Yen", "¥"),
    ]
    cur.executemany("INSERT OR IGNORE INTO currencies VALUES (?,?,?)", currencies)


def _rand_noise(base: float) -> float:
    """Return *base* plus/minus up to 20 % random noise (two-decimal precision)."""
    return round(base * random.uniform(0.8, 1.2), 2)


def populate_financial_data(cur: sqlite3.Cursor) -> None:
    """Insert both the *essential* and *distractor* financial rows."""
    # ------------------------------------------------------------------
    # 1️⃣  Core data for the ICS segment – required to compute the answer
    # ------------------------------------------------------------------
    ics_rows = [
        # (metric_id, segment_id, year, amount_millions)
        (1, 1, 2015, 7322),
        (1, 1, 2014, 8461),
        (1, 1, 2013, 8651),
        (2, 1, 2015, 15151),
        (2, 1, 2014, 15197),
        (2, 1, 2013, 15721),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO yearly_financials (metric_id, segment_id, year, amount_millions) VALUES (?,?,?,?)",
        ics_rows,
    )

    # ------------------------------------------------------------------
    # 2️⃣  Extra rows for other segments – pure distraction
    # ------------------------------------------------------------------
    other_years = [2012, 2013, 2014, 2015, 2016, 2017]
    for seg_id in (2, 3, 4):
        for year in other_years:
            for metric_id in range(1, 8):
                base = 1000 + 50 * metric_id + 200 * (year - 2010)  # deterministic base
                amount = _rand_noise(base)
                cur.execute(
                    "INSERT OR IGNORE INTO yearly_financials (metric_id, segment_id, year, amount_millions) VALUES (?,?,?,?)",
                    (metric_id, seg_id, year, amount),
                )

    # ------------------------------------------------------------------
    # 3️⃣  Additional noisy rows for ICS (irrelevant metrics / years)
    # ------------------------------------------------------------------
    for metric_id in (3, 4, 5, 6, 7):
        for year in (2016, 2017, 2012):
            amount = _rand_noise(5000)
            cur.execute(
                "INSERT OR IGNORE INTO yearly_financials (metric_id, segment_id, year, amount_millions) VALUES (?,?,?,?)",
                (metric_id, 1, year, amount),
            )


def generate_database(db_path: str) -> None:
    """Create and populate the augmented SQLite DB at *db_path*."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        build_schema(cur)
        populate_reference_data(cur)
        populate_financial_data(cur)
        conn.commit()
    finally:
        conn.close()


###############################################################################
# CLI entry-point
###############################################################################
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (bug-fixed).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()

    generate_database(args.output)
