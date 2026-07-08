import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
#  Synthetic Finance DB – Augmented version
# ---------------------------------------------------------------------------
#  This generator creates a SIGNIFICANTLY more elaborate SQLite schema than the
#  base version.  The goal is to force an answering agent to navigate a richer
#  information space while *still* allowing the correct answer (the minimum
#  “intrinsic value per share” of 9) to be recovered via a reasonable tool
#  chain.
#
#  Schema overview
#  ---------------
#  metric_categories          : High-level buckets (e.g. “option pricing model”).
#  metrics                    : Individual metrics.  Each belongs to a category.
#  yearly_metric_values       : Numbers for (metric, year).
#  currencies                 : Currency symbols (adds noise – not strictly used).
#  metric_currency            : Which currency a metric is denominated in.
#  footnotes                  : Random explanatory texts (decoys, extra noise).
#
#  Extra unrelated data (decoy rows, irrelevant categories, etc.) are inserted
#  to make the DB non-trivial and to introduce tempting but incorrect paths for
#  the agent.  However, the *true* data needed to answer the target question is
#  faithfully represented.
# ---------------------------------------------------------------------------


# -----------------------------
#  Helper creation functions
# -----------------------------

def exec_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script."""
    conn.executescript(script)
    conn.commit()


# -----------------------------
#  Schema definition
# -----------------------------

def build_schema(conn: sqlite3.Connection):
    schema_sql = """
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS metric_categories (
        category_id   INTEGER PRIMARY KEY,
        category_name TEXT UNIQUE NOT NULL
    );

    CREATE TABLE IF NOT EXISTS metrics (
        metric_id     INTEGER PRIMARY KEY,
        name          TEXT UNIQUE NOT NULL,
        category_id   INTEGER NOT NULL,
        description   TEXT,
        FOREIGN KEY (category_id) REFERENCES metric_categories(category_id)
    );

    CREATE TABLE IF NOT EXISTS yearly_metric_values (
        metric_id INTEGER NOT NULL,
        year      INTEGER NOT NULL,
        value     REAL    NOT NULL,
        PRIMARY KEY (metric_id, year),
        FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
    );

    CREATE TABLE IF NOT EXISTS currencies (
        currency_code TEXT PRIMARY KEY,
        symbol        TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS metric_currency (
        metric_id     INTEGER PRIMARY KEY,
        currency_code TEXT NOT NULL,
        FOREIGN KEY (metric_id) REFERENCES metrics(metric_id),
        FOREIGN KEY (currency_code) REFERENCES currencies(currency_code)
    );

    CREATE TABLE IF NOT EXISTS footnotes (
        note_id   INTEGER PRIMARY KEY,
        metric_id INTEGER,
        note_text TEXT,
        FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
    );
    """
    exec_script(conn, schema_sql)


# -----------------------------
#  Data insertion helpers
# -----------------------------

def seed_categories(conn: sqlite3.Connection) -> dict:
    """Insert canonical + decoy categories.  Returns mapping name->id."""
    categories = [
        "option pricing model",          # relevant
        "employee benefits",             # decoy
        "sales statistics",              # decoy
        "manufacturing KPIs"             # decoy
    ]
    cur = conn.cursor()
    mapping = {}
    for name in categories:
        cur.execute(
            "INSERT OR IGNORE INTO metric_categories (category_name) VALUES (?)",
            (name,)
        )
        cur.execute(
            "SELECT category_id FROM metric_categories WHERE category_name = ?",
            (name,)
        )
        mapping[name] = cur.fetchone()[0]
    conn.commit()
    return mapping


def seed_currencies(conn: sqlite3.Connection):
    cur = conn.cursor()
    data = [
        ("USD", "$"),
        ("EUR", "€"),
        ("GBP", "£"),
        ("JPY", "¥"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO currencies (currency_code, symbol) VALUES (?, ?)",
        data,
    )
    conn.commit()


def insert_metric(conn: sqlite3.Connection, name: str, category_id: int, currency_code: str, description: str = None) -> int:
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO metrics (name, category_id, description) VALUES (?, ?, ?)",
        (name.lower(), category_id, description),
    )
    cur.execute("SELECT metric_id FROM metrics WHERE name = ?", (name.lower(),))
    metric_id = cur.fetchone()[0]

    # attach currency mapping
    cur.execute(
        "INSERT OR IGNORE INTO metric_currency (metric_id, currency_code) VALUES (?, ?)",
        (metric_id, currency_code),
    )
    conn.commit()
    return metric_id


def seed_metrics_and_values(conn: sqlite3.Connection, category_map: dict):
    """Populate both real and decoy metrics plus their yearly values."""
    rng = random.Random(42)
    cur = conn.cursor()

    # 1. REAL metric – intrinsic value per share
    intrinsic_metric_id = insert_metric(
        conn,
        name="intrinsic value per share",
        category_id=category_map["option pricing model"],
        currency_code="USD",
        description="Weighted-average intrinsic value used in Black-Scholes model (per share)",
    )

    intrinsic_values = {
        2018: 9.0,
        2017: 10.0,
        2016: 18.0,
    }
    cur.executemany(
        "INSERT OR REPLACE INTO yearly_metric_values (metric_id, year, value) VALUES (?, ?, ?)",
        [(intrinsic_metric_id, yr, val) for yr, val in intrinsic_values.items()],
    )

    # 2. REAL metrics in same category (decoy but legitimate)
    other_option_metrics: List[Tuple[str, dict]] = [
        ("exercise proceeds", {2018: 7.0, 2017: 11.0, 2016: 15.0}),
        ("income tax benefit realized", {2018: 2.0, 2017: 3.0, 2016: 6.0}),
        ("volatility assumption", {2018: 0.32, 2017: 0.30, 2016: 0.29}),
    ]
    for name, yearly in other_option_metrics:
        m_id = insert_metric(
            conn,
            name=name,
            category_id=category_map["option pricing model"],
            currency_code="USD",
        )
        cur.executemany(
            "INSERT OR REPLACE INTO yearly_metric_values (metric_id, year, value) VALUES (?, ?, ?)",
            [(m_id, yr, val) for yr, val in yearly.items()],
        )

    # 3. DECOY metrics in other categories with many synthetic rows
    decoy_specs = [
        ("average salary", "employee benefits"),
        ("headcount", "employee benefits"),
        ("net rev per region", "sales statistics"),
        ("units produced", "manufacturing KPIs"),
    ]

    for name, cat in decoy_specs:
        m_id = insert_metric(
            conn,
            name=name,
            category_id=category_map[cat],
            currency_code=rng.choice(["USD", "EUR", "GBP", "JPY"]),
        )
        # Populate 2014-2021 with random values
        for year in range(2014, 2022):
            value = round(rng.uniform(1, 500), 2)
            cur.execute(
                "INSERT OR REPLACE INTO yearly_metric_values (metric_id, year, value) VALUES (?, ?, ?)",
                (m_id, year, value),
            )

    conn.commit()

    # 4. Footnotes (pure noise)
    cur.execute(
        "INSERT OR IGNORE INTO footnotes (metric_id, note_text) VALUES (?, ?)",
        (intrinsic_metric_id, "Calculated using the Black-Scholes option-pricing model.")
    )
    conn.commit()


# -----------------------------
#  Main entry point
# -----------------------------

def main(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        cat_map = seed_categories(conn)
        seed_currencies(conn)
        seed_metrics_and_values(conn, cat_map)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for option metrics question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database to create")
    args = parser.parse_args()

    main(Path(args.output))