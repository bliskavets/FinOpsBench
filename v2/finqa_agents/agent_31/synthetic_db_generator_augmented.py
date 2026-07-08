import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Canonical quarterly revenue percentage data that must remain accurate.
# ---------------------------------------------------------------------------
CANONICAL_PCT = {
    2016: {"first": 22, "second": 26, "third": 26, "fourth": 26},
    2015: {"first": 22, "second": 25, "third": 26, "fourth": 27},
    2014: {"first": 22, "second": 25, "third": 26, "fourth": 27},
}

# Add a couple of *decoy* years whose data are generated randomly so that an
# agent has a higher chance of being distracted when exploring the DB.
DECOY_YEARS = [2013, 2017, 2018]
random.seed(42)  # deterministic noise


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

CREATE_STATEMENTS = [
    # Reference table that enumerates quarters once.
    """
    CREATE TABLE IF NOT EXISTS quarter_ref (
        quarter_id INTEGER PRIMARY KEY,
        name       TEXT UNIQUE NOT NULL,          -- e.g. "first"
        q_order    INTEGER NOT NULL              -- 1 .. 4 so we can ORDER BY
    );
    """,
    # Reference table for fiscal years.
    """
    CREATE TABLE IF NOT EXISTS year_ref (
        year_id INTEGER PRIMARY KEY,
        fiscal_year INTEGER UNIQUE NOT NULL,
        notes TEXT
    );
    """,
    # Fact table that stores *multiple* metrics per (year, quarter).
    """
    CREATE TABLE IF NOT EXISTS quarterly_metrics (
        year_id     INTEGER NOT NULL,
        quarter_id  INTEGER NOT NULL,
        metric_code TEXT NOT NULL,      -- e.g. "revenue_pct", "gross_profit%", etc.
        value_num   REAL NOT NULL,
        PRIMARY KEY (year_id, quarter_id, metric_code),
        FOREIGN KEY (year_id)    REFERENCES year_ref(year_id),
        FOREIGN KEY (quarter_id) REFERENCES quarter_ref(quarter_id)
    );
    """,
    # Completely unrelated table – adds noise to the DB.
    """
    CREATE TABLE IF NOT EXISTS remediation_costs (
        site_id INTEGER PRIMARY KEY,
        year_id INTEGER NOT NULL,
        cost_musd REAL NOT NULL,
        description TEXT,
        FOREIGN KEY (year_id) REFERENCES year_ref(year_id)
    );
    """,
]


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    for stmt in CREATE_STATEMENTS:
        cur.execute(stmt)
    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

QUARTER_MAPPING = [
    (1, "first"),
    (2, "second"),
    (3, "third"),
    (4, "fourth"),
]


def populate_quarter_ref(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT OR IGNORE INTO quarter_ref (quarter_id, name, q_order) VALUES (?,?,?);",
        [(qid, qname, qid) for qid, qname in QUARTER_MAPPING],
    )
    conn.commit()


def populate_year_ref(conn: sqlite3.Connection) -> None:
    # Canonical + decoy years
    all_years = sorted(set(CANONICAL_PCT.keys()) | set(DECOY_YEARS))
    cur = conn.cursor()
    for yr in all_years:
        cur.execute(
            "INSERT OR IGNORE INTO year_ref (fiscal_year, notes) VALUES (?, ?);",
            (yr, f"Synthetic data for {yr}"),
        )
    conn.commit()


def _get_year_id(conn: sqlite3.Connection, fiscal_year: int) -> int:
    cur = conn.execute("SELECT year_id FROM year_ref WHERE fiscal_year = ?;", (fiscal_year,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Year {fiscal_year} not found in year_ref after insertion.")
    return int(res[0])


def _get_quarter_id(conn: sqlite3.Connection, quarter_name: str) -> int:
    cur = conn.execute("SELECT quarter_id FROM quarter_ref WHERE name = ?;", (quarter_name,))
    res = cur.fetchone()
    if res is None:
        raise ValueError(f"Quarter '{quarter_name}' not found in quarter_ref.")
    return int(res[0])


def populate_quarterly_metrics(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert canonical revenue_pct metric.
    for fiscal_year, quarters in CANONICAL_PCT.items():
        year_id = _get_year_id(conn, fiscal_year)
        for q_name, pct in quarters.items():
            q_id = _get_quarter_id(conn, q_name)
            cur.execute(
                """
                INSERT OR REPLACE INTO quarterly_metrics (year_id, quarter_id, metric_code, value_num)
                VALUES (?,?,?,?);
                """,
                (year_id, q_id, "revenue_pct", pct),
            )

    # Insert decoy revenue_pct values (random) and a second metric for *all* years.
    for fiscal_year in sorted(set(DECOY_YEARS)):
        year_id = _get_year_id(conn, fiscal_year)
        for q_id, q_name in QUARTER_MAPPING:
            # Random revenue percentages between 15 and 35.
            rnd_pct = random.randint(15, 35)
            cur.execute(
                "INSERT OR REPLACE INTO quarterly_metrics (year_id, quarter_id, metric_code, value_num) VALUES (?,?,?,?);",
                (year_id, q_id, "revenue_pct", rnd_pct),
            )

    # Add an irrelevant "gross_profit%" metric for every (year, quarter) to increase noise.
    all_years_full = sorted(set(CANONICAL_PCT.keys()) | set(DECOY_YEARS))
    for fiscal_year in all_years_full:
        year_id = _get_year_id(conn, fiscal_year)
        for q_id, _q_name in QUARTER_MAPPING:
            cur.execute(
                "INSERT OR REPLACE INTO quarterly_metrics (year_id, quarter_id, metric_code, value_num) VALUES (?,?,?,?);",
                (year_id, q_id, "gross_profit_pct", random.randint(10, 60)),
            )

    conn.commit()


def populate_remediation_costs(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    site_id = 1
    for fiscal_year in sorted(set(CANONICAL_PCT.keys()) | set(DECOY_YEARS)):
        year_id = _get_year_id(conn, fiscal_year)
        # Randomly decide whether to insert a remediation record for this year.
        if random.random() < 0.6:
            cur.execute(
                "INSERT INTO remediation_costs (site_id, year_id, cost_musd, description) VALUES (?,?,?,?);",
                (site_id, year_id, round(random.uniform(1.0, 30.0), 1), "Synthetic cleanup site"),
            )
            site_id += 1
    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB with additional complexity."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Always start from a clean slate for determinism.

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_quarter_ref(conn)
        populate_year_ref(conn)
        populate_quarterly_metrics(conn)
        populate_remediation_costs(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
