import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

################################################################################
#                     AUGMENTED SYNTHETIC DATABASE GENERATOR                   #
################################################################################
# This script is identical in spirit to the previous version but fixes a bug in
# `get_owner_id` which produced an invalid column name (e.g. *entitie_id*). We
# now use an explicit mapping between table-name and primary-key column.
################################################################################

# ---------------------------------------------------------------------------
# Helpers for generating *distractor* data (not required for the answer)
# ---------------------------------------------------------------------------

def random_entities(count: int) -> List[Tuple[str, str]]:
    """Return a list of random (entity_name, sector) tuples."""
    sectors = [
        "Banking",
        "Insurance",
        "Asset Management",
        "FinTech",
        "Real Estate",
        "Brokerage",
    ]
    base_names = [
        "Alpha",
        "Beta",
        "Gamma",
        "Delta",
        "Epsilon",
        "Zeta",
        "Theta",
        "Lambda",
        "Omicron",
        "Sigma",
        "Tau",
        "Upsilon",
        "Phi",
        "Omega",
    ]

    output: List[Tuple[str, str]] = []
    for _ in range(count):
        name = f"{random.choice(base_names)} Capital Holdings"
        sector = random.choice(sectors)
        output.append((name, sector))
    return output


def random_yearly_returns(years: List[int]) -> List[float]:
    """Generate a pseudo-realistic cumulative return series (base 100)."""
    base = 100.0
    results = [base]
    for _ in years[1:]:
        change_pct = random.uniform(-0.4, 0.4)
        base = round(base * (1 + change_pct), 2)
        results.append(base)
    return results

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS entities (
            entity_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            sector      TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benchmarks (
            benchmark_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE,
            category     TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_returns (
            yr_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_type TEXT    NOT NULL,  -- 'entity' or 'benchmark'
            owner_id   INTEGER NOT NULL,  -- FK into entities/benchmarks tables
            year       INTEGER NOT NULL,
            cum_value  REAL    NOT NULL,
            UNIQUE(owner_type, owner_id, year)
        );
        """
    )

    # Purely distractive table – not needed for the answer
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS benchmark_composition (
            benchmark_id INTEGER,
            entity_id    INTEGER,
            weight       REAL,
            PRIMARY KEY (benchmark_id, entity_id)
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

def insert_entities(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Critical entity
    cur.execute(
        "INSERT OR IGNORE INTO entities (name, sector) VALUES (?, ?)",
        ("State Street Corporation", "Asset Management"),
    )

    # Distractor entities
    for name, sector in random_entities(15):
        cur.execute(
            "INSERT OR IGNORE INTO entities (name, sector) VALUES (?, ?)",
            (name, sector),
        )

    conn.commit()


def insert_benchmarks(conn: sqlite3.Connection):
    cur = conn.cursor()
    benchmarks = [
        ("S&P 500 Index", "broad_market"),
        ("S&P Financial Index", "financial_sector"),
        ("Dow Jones Industrial Average", "broad_market"),
        ("NASDAQ Composite", "broad_market"),
    ]
    for name, category in benchmarks:
        cur.execute(
            "INSERT OR IGNORE INTO benchmarks (name, category) VALUES (?, ?)",
            (name, category),
        )
    conn.commit()


# Correct mapping from table name to primary-key column
_PK_MAP = {
    "entities": "entity_id",
    "benchmarks": "benchmark_id",
}

def get_owner_id(conn: sqlite3.Connection, table: str, name: str) -> int:
    """Return primary-key id for *name* in *table* (case-insensitive)."""
    if table not in _PK_MAP:
        raise ValueError(f"Unsupported table '{table}'. Expected one of {list(_PK_MAP)}")

    pk_col = _PK_MAP[table]

    cur = conn.cursor()
    cur.execute(
        f"SELECT {pk_col} FROM {table} WHERE LOWER(name) = LOWER(?)",
        (name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"{table.capitalize()} named '{name}' not found in DB.")
    return row[0]


def insert_yearly_returns(conn: sqlite3.Connection):
    cur = conn.cursor()
    years_core = [2007, 2008, 2009, 2010, 2011, 2012]

    # --- Critical data for State Street Corporation ---
    state_street_id = get_owner_id(conn, "entities", "State Street Corporation")
    ss_values = {2007: 100.0, 2008: 49.0, 2009: 55.0, 2010: 58.0, 2011: 52.0, 2012: 61.0}
    for yr, val in ss_values.items():
        cur.execute(
            """
            INSERT OR IGNORE INTO yearly_returns (owner_type, owner_id, year, cum_value)
            VALUES ('entity', ?, ?, ?)
            """,
            (state_street_id, yr, val),
        )

    # --- Benchmarks (for realism; not required for the answer) ---
    sp500_id = get_owner_id(conn, "benchmarks", "S&P 500 Index")
    sp500_vals = {2007: 100.0, 2008: 63.0, 2009: 80.0, 2010: 92.0, 2011: 94.0, 2012: 109.0}
    for yr, val in sp500_vals.items():
        cur.execute(
            "INSERT OR IGNORE INTO yearly_returns (owner_type, owner_id, year, cum_value) VALUES ('benchmark', ?, ?, ?)",
            (sp500_id, yr, val),
        )

    fin_idx_id = get_owner_id(conn, "benchmarks", "S&P Financial Index")
    fin_vals = {2007: 100.0, 2008: 45.0, 2009: 52.0, 2010: 59.0, 2011: 49.0, 2012: 63.0}
    for yr, val in fin_vals.items():
        cur.execute(
            "INSERT OR IGNORE INTO yearly_returns (owner_type, owner_id, year, cum_value) VALUES ('benchmark', ?, ?, ?)",
            (fin_idx_id, yr, val),
        )

    # --- Distractor returns for other entities/benchmarks ---
    years_full = list(range(2006, 2014))

    # Other entities
    cur.execute("SELECT entity_id FROM entities WHERE name <> 'State Street Corporation'")
    for (eid,) in cur.fetchall():
        vals = random_yearly_returns(years_full)
        for yr, val in zip(years_full, vals):
            cur.execute(
                "INSERT OR IGNORE INTO yearly_returns (owner_type, owner_id, year, cum_value) VALUES ('entity', ?, ?, ?)",
                (eid, yr, val),
            )

    # Other benchmarks
    cur.execute("SELECT benchmark_id FROM benchmarks WHERE name NOT LIKE 'S&P %'")
    for (bid,) in cur.fetchall():
        vals = random_yearly_returns(years_full)
        for yr, val in zip(years_full, vals):
            cur.execute(
                "INSERT OR IGNORE INTO yearly_returns (owner_type, owner_id, year, cum_value) VALUES ('benchmark', ?, ?, ?)",
                (bid, yr, val),
            )

    conn.commit()


def insert_benchmark_composition(conn: sqlite3.Connection):
    """Fill benchmark_composition with random weights – pure distraction."""
    cur = conn.cursor()
    cur.execute("SELECT benchmark_id FROM benchmarks")
    benchmark_ids = [row[0] for row in cur.fetchall()]
    cur.execute("SELECT entity_id FROM entities")
    entity_ids = [row[0] for row in cur.fetchall()]

    for bid in benchmark_ids:
        sampled = random.sample(entity_ids, k=min(10, len(entity_ids)))
        remaining = 1.0
        for eid in sampled[:-1]:
            w = round(random.uniform(0.01, remaining - 0.01), 4)
            remaining -= w
            cur.execute(
                "INSERT OR IGNORE INTO benchmark_composition (benchmark_id, entity_id, weight) VALUES (?, ?, ?)",
                (bid, eid, w),
            )
        # final entity gets the leftover weight
        cur.execute(
            "INSERT OR IGNORE INTO benchmark_composition (benchmark_id, entity_id, weight) VALUES (?, ?, ?)",
            (bid, sampled[-1], round(remaining, 4)),
        )
    conn.commit()

# ---------------------------------------------------------------------------
# Build DB (public API)
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(db_path)) as conn:
        create_schema(conn)
        insert_entities(conn)
        insert_benchmarks(conn)
        insert_yearly_returns(conn)
        insert_benchmark_composition(conn)

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database (fixed version).")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="SQLite DB file to create or overwrite.",
    )
    args = parser.parse_args()

    random.seed(42)  # make generation deterministic for tests
    build_database(Path(args.output))
