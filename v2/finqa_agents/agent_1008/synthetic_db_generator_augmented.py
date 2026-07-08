import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This *augmented* generator builds a richer, more cluttered SQLite schema than
# the minimal version produced earlier.  The additional tables/rows are intended
# to mis-direct naïve agents while still allowing a deliberate agent (armed with
# the right tools) to recover the correct answer by following a multi-hop path.
# -----------------------------------------------------------------------------
# 1.  sbc_quarterly
#     -----------------------------
#     year        INTEGER
#     quarter     INTEGER   -- 1-4
#     tax_status  TEXT      -- "net"  | "pre"
#     amount      REAL      -- in millions USD
#     PRIMARY KEY (year, quarter, tax_status)
#
#     The annual net-of-tax totals embedded in the scenario are disaggregated
#     into quarterly observations so that an additional aggregation step is
#     required to obtain yearly figures.
#
# 2.  headcount_by_function   (decoy)
# 3.  rnd_spend_quarterly     (decoy)
# 4.  daily_stock_price       (decoy & *huge* row count to tempt an agent into
#                              expensive calls)
# -----------------------------------------------------------------------------

# ----  True monetary figures we ultimately care about -------------------------
ANNUAL_TOTALS: Dict[int, Dict[str, float]] = {
    # year : { "net": net_of_tax , "pre": pre_tax }
    2013: {"net": 32.9, "pre": 48.5},
    2012: {"net": 38.4, "pre": 55.0},
    2011: {"net": 42.7, "pre": 60.5},
    # Additional irrelevant years (noise) -------------------------------------
    2010: {"net": 45.3, "pre": 64.1},
    2014: {"net": 29.8, "pre": 44.2},
}

# We deterministically split annual totals into quarter buckets so that summing
# the quarters reproduces the annual amount.  Using fixed weights keeps the DB
# generation reproducible.
_QUARTER_WEIGHTS = (0.23, 0.24, 0.26, 0.27)
assert abs(sum(_QUARTER_WEIGHTS) - 1.0) < 1e-6, "Quarter weights must sum to 1.0"


def _annual_to_quarters(total: float):
    """Yield four numbers whose sum equals *total* (rounded to 1-decimal)."""
    q_values = [round(total * w, 1) for w in _QUARTER_WEIGHTS]
    # Due to rounding the sum might drift by ±0.1; adjust last quarter.
    diff = round(total - sum(q_values), 1)
    q_values[-1] = round(q_values[-1] + diff, 1)
    return q_values  # list[float] len==4


# -----------------------------------------------------------------------------
# DATABASE CONSTRUCTION
# -----------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Core table --------------------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS sbc_quarterly;")
    cur.execute(
        """
        CREATE TABLE sbc_quarterly (
            year        INTEGER NOT NULL,
            quarter     INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            tax_status  TEXT    NOT NULL CHECK(tax_status IN ('net','pre')),
            amount      REAL    NOT NULL,
            PRIMARY KEY (year, quarter, tax_status)
        );
        """
    )

    # Decoy tables -----------------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS headcount_by_function;")
    cur.execute(
        """CREATE TABLE headcount_by_function (
                year INTEGER,
                function TEXT,
                employees INTEGER,
                PRIMARY KEY (year, function)
            );"""
    )

    cur.execute("DROP TABLE IF EXISTS rnd_spend_quarterly;")
    cur.execute(
        """CREATE TABLE rnd_spend_quarterly (
                year INTEGER,
                quarter INTEGER CHECK(quarter BETWEEN 1 AND 4),
                spend REAL,
                PRIMARY KEY (year, quarter)
            );"""
    )

    cur.execute("DROP TABLE IF EXISTS daily_stock_price;")
    cur.execute(
        """CREATE TABLE daily_stock_price (
                trade_date TEXT PRIMARY KEY,
                open REAL,
                close REAL,
                volume INTEGER
            );"""
    )

    conn.commit()


def _populate_core(conn: sqlite3.Connection) -> None:
    """Insert quarterly share-based compensation figures (net & pre)."""
    cur = conn.cursor()

    rows = []

    for year, values in ANNUAL_TOTALS.items():
        for tax_status in ("net", "pre"):
            total = values[tax_status]
            q_amounts = _annual_to_quarters(total)
            for q, amt in enumerate(q_amounts, start=1):
                rows.append((year, q, tax_status, amt))

    cur.executemany(
        "INSERT INTO sbc_quarterly (year, quarter, tax_status, amount) VALUES (?,?,?,?);",
        rows,
    )
    conn.commit()


def _populate_decoys(conn: sqlite3.Connection) -> None:
    """Fill the distraction tables with pseudo-random but deterministic data."""
    cur = conn.cursor()

    random.seed(42)  # reproducibility

    # Headcount --------------------------------------------------------------
    functions = ["R&D", "Sales", "G&A", "Manufacturing", "Customer Success"]
    for year in range(2009, 2015):
        base = 8000 + (year - 2009) * 320  # gently rising trend
        for fn in functions:
            jitter = random.randint(-120, 120)
            cur.execute(
                "INSERT INTO headcount_by_function (year, function, employees) VALUES (?,?,?);",
                (year, fn, base + jitter),
            )

    # R&D spend --------------------------------------------------------------
    for year in range(2009, 2015):
        for q in range(1, 5):
            spend = round(random.uniform(80, 150), 1)
            cur.execute(
                "INSERT INTO rnd_spend_quarterly (year, quarter, spend) VALUES (?,?,?);",
                (year, q, spend),
            )

    # Daily stock price (just a handful of days; enough to look bulky) -------
    import datetime as _dt

    start = _dt.date(2012, 1, 3)
    for i in range(0, 365 * 3, 7):  # weekly rows over three years
        day = start + _dt.timedelta(days=i)
        open_px = round(random.uniform(50, 120), 2)
        close_px = round(open_px + random.uniform(-2, 2), 2)
        volume = random.randint(500_000, 3_000_000)
        cur.execute(
            "INSERT INTO daily_stock_price (trade_date, open, close, volume) VALUES (?,?,?,?);",
            (day.isoformat(), open_px, close_px, volume),
        )

    conn.commit()


# -----------------------------------------------------------------------------
# PUBLIC ENTRY POINT
# -----------------------------------------------------------------------------

def create_database(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        _create_schema(conn)
        _populate_core(conn)
        _populate_decoys(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database should be saved.",
    )
    args = parser.parse_args()
    create_database(Path(args.output))


if __name__ == "__main__":
    main()
