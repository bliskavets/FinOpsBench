import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List

# ---------------------------------------------------------------------------
# 🗄️  Schema creation helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create a richer, more normalized schema than the original version.

    Tables
    ======
    1. companies        : master list of companies / indices.
    2. metrics          : list of financial metrics stored in the DB.
    3. returns          : metric values for each company/year combination.
    4. groups           : logical groupings (e.g. "Index", "Tech Giants").
    5. group_membership : many-to-many relation company <-> group.
    6. holiday_calendar : completely unrelated noise table.
    """

    cur = conn.cursor()

    # Master tables ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Fact table ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS returns (
            company_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (company_id, fiscal_year, metric_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        );
        """
    )

    # Groupings ----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS groups (
            group_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            group_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS group_membership (
            company_id INTEGER,
            group_id   INTEGER,
            PRIMARY KEY (company_id, group_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (group_id)   REFERENCES groups(group_id)
        );
        """
    )

    # Noise table --------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS holiday_calendar (
            holiday_dt   TEXT PRIMARY KEY,
            holiday_name TEXT
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# 🔧  Data insertion helpers
# ---------------------------------------------------------------------------

def insert_master_data(cur: sqlite3.Cursor, table: str, names: List[str]) -> Dict[str, int]:
    """Insert rows into a master table (companies, metrics, groups).

    Because singular column names are *not* always derivable from the plural
    table names (e.g. **companies → company_name**), we maintain an explicit
    mapping so we don't generate invalid column names such as *"companie_name"*.

    Returns
    -------
    Dict[str, int]
        Mapping from the human-readable *name* to its surrogate *id* in the DB.
    """

    column_map = {
        "companies": ("company_id", "company_name"),
        "metrics":   ("metric_id", "metric_name"),
        "groups":    ("group_id", "group_name"),
    }

    if table not in column_map:
        raise ValueError(f"Unsupported master table: {table}")

    id_col, name_col = column_map[table]
    mapping: Dict[str, int] = {}

    for name in names:
        cur.execute(f"INSERT OR IGNORE INTO {table} ({name_col}) VALUES (?)", (name,))
        cur.execute(f"SELECT {id_col} FROM {table} WHERE {name_col} = ?", (name,))
        mapping[name] = cur.fetchone()[0]

    return mapping


# ---------------------------------------------------------------------------
# 🌱  Populate the database with synthetic data
# ---------------------------------------------------------------------------

def populate_data(conn: sqlite3.Connection):
    """Populate schema with synthetic yet coherent data (and lots of noise)."""

    cur = conn.cursor()

    # ------------------------------ Master data -------------------------
    companies = [
        "Apple Inc.",
        "Microsoft Corp.",
        "Alphabet Inc.",
        "Amazon.com Inc.",
        "IBM Corp.",
        "S&P 500 Index",
        "S&P Information Technology Index",
        "Dow Jones U.S. Technology Supersector Index",
        "Tesla Inc.",
    ]

    metrics = [
        "CUMULATIVE_VALUE",            # ✅ Needed for the task
        "DIVIDEND_YIELD",              # 🔀 Noise
        "TOTAL_RETURN",                # 🔀 Noise
        "CUMULATIVE_VALUE_ADJUSTED",   # 🔀 Decoy
    ]

    groups = ["Equities", "Indices", "Tech Giants", "Legacy Tech"]

    company_ids = insert_master_data(cur, "companies", companies)
    metric_ids  = insert_master_data(cur, "metrics",   metrics)
    group_ids   = insert_master_data(cur, "groups",    groups)

    # Randomly assign companies to (possibly multiple) groups -------------
    for comp in companies:
        shuffled = list(group_ids.values())
        random.shuffle(shuffled)
        for gid in shuffled[: random.randint(1, 2)]:
            cur.execute(
                "INSERT OR IGNORE INTO group_membership (company_id, group_id) VALUES (?, ?)",
                (company_ids[comp], gid),
            )

    # Noise: holiday calendar -------------------------------------------
    holidays = [
        ("2014-12-25", "Christmas Day"),
        ("2015-01-01", "New Year"),
        ("2015-07-04", "Independence Day"),
    ]
    cur.executemany("INSERT OR IGNORE INTO holiday_calendar VALUES (?, ?)", holidays)

    # Helper to insert a metric series -----------------------------------
    def insert_series(name: str, series: Dict[int, float], *, metric: str = "CUMULATIVE_VALUE"):
        for yr, val in series.items():
            cur.execute(
                """
                INSERT OR REPLACE INTO returns (company_id, fiscal_year, metric_id, value)
                VALUES (?, ?, ?, ?)
                """,
                (company_ids[name], yr, metric_ids[metric], val),
            )

    # Apple time-series (REQUIRED for final answer) ----------------------
    apple_series = {2010: 100, 2011: 138, 2012: 229, 2013: 170, 2014: 254, 2015: 294}
    insert_series("Apple Inc.", apple_series, metric="CUMULATIVE_VALUE")

    # Decoy metrics for Apple -------------------------------------------
    insert_series("Apple Inc.", {yr: val * 1.02 for yr, val in apple_series.items()}, metric="CUMULATIVE_VALUE_ADJUSTED")
    insert_series("Apple Inc.", {yr: random.uniform(0.5, 2.5) for yr in apple_series}, metric="DIVIDEND_YIELD")

    # Other companies – semi-random plausible cumulative values ----------
    def gen_random_series(base: int = 100, years: List[int] | None = None):
        years = years or [2010, 2011, 2012, 2013, 2014, 2015]
        val = base
        out: Dict[int, float] = {}
        for yr in years:
            val += random.uniform(-10, 40)  # random walk with drift
            out[yr] = round(max(val, 50))
        return out

    for comp in companies:
        if comp == "Apple Inc.":
            continue  # already inserted
        insert_series(comp, gen_random_series())

    conn.commit()


# ---------------------------------------------------------------------------
# 🚀  CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database (with extra noise).")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create / overwrite.")
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    if db_path.exists():
        db_path.unlink()  # start fresh for determinism

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
