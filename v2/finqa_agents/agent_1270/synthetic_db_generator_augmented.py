import argparse
import os
import random
import sqlite3
from typing import List, Tuple


"""
This augmented database widens the schema so that the value that ultimately
matters (the *difference* between the fair-value of the securities held in the
nuclear decommissioning trust funds and the amounts deposited plus their
earnings) is *not* stored directly.  Instead, it must be derived from two
component figures that live in a separate table.  Additional noise entities and
metrics are inserted to increase the search space for an agentic model.
"""


# ---------------------------------------------------------------------------
# Helper data used to populate the database
# ---------------------------------------------------------------------------

diff_data: List[Tuple[str, int, float]] = [
    ("entergy arkansas", 2002, 35.3),
    ("entergy arkansas", 2001, 69.8),
    ("entergy gulf states", 2002, 1.4),
    ("entergy gulf states", 2001, 18.5),
    ("entergy louisiana", 2002, -0.3),
    ("entergy louisiana", 2001, 8.2),
    ("system energy", 2002, -14.5),
    ("system energy", 2001, -1.6),
]

# Some extra – totally irrelevant – companies that will serve as distractors
extra_companies = [
    ("delta utilities", "DLU", "domestic utility"),
    ("magnolia power", "MAG", "non-regulated"),
    ("pelican energy", "PEL", "generation"),
]

# Extra metrics (noise)
metric_types_seed = [
    ("REV", "Total revenue (USD millions)"),
    ("CAPEX", "Capital expenditure (USD millions)"),
    ("OPEX", "Operating expense (USD millions)"),
    ("TRUST_FAIR_VALUE", "Fair value of decommissioning trust securities (USD millions)"),
    ("TRUST_DEPOSIT", "Deposits + earnings of decommissioning trust (USD millions)"),
]


# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

SCHEMA_SQL = {
    "companies": """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE,
            ticker  TEXT,
            segment TEXT
        );
    """,

    "metric_types": """
        CREATE TABLE metric_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL
        );
    """,

    "financial_metrics": """
        CREATE TABLE financial_metrics (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id     INTEGER NOT NULL,
            metric_type_id INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            value          REAL    NOT NULL,
            FOREIGN KEY (company_id)     REFERENCES companies(id),
            FOREIGN KEY (metric_type_id) REFERENCES metric_types(id)
        );
    """,

    # Table that stores *both* fair-value and deposit figures for each company & year
    "trust_fund_components": """
        CREATE TABLE trust_fund_components (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            fair_value  REAL NOT NULL,   -- USD millions
            deposits    REAL NOT NULL,   -- USD millions (deposits + earnings)
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
    """,
}


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_companies(cur) -> None:
    """Insert both the real Entergy-related companies and extra distractors."""
    for name, ticker, segment in [
        ("entergy arkansas", "EAK", "domestic utility"),
        ("entergy gulf states", "EGS", "domestic utility"),
        ("entergy louisiana", "ELA", "domestic utility"),
        ("system energy", "SYS", "generation"),
    ] + extra_companies:
        cur.execute(
            "INSERT INTO companies (name, ticker, segment) VALUES (?, ?, ?)",
            (name, ticker, segment),
        )


def insert_metric_types(cur) -> None:
    for code, desc in metric_types_seed:
        cur.execute(
            "INSERT OR IGNORE INTO metric_types (code, description) VALUES (?, ?)",
            (code, desc),
        )


def company_id(cur, name: str) -> int:
    cur.execute("SELECT id FROM companies WHERE lower(name) = lower(?)", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{name}' not present in companies table.")
    return row[0]


def metric_type_id(cur, code: str) -> int:
    cur.execute("SELECT id FROM metric_types WHERE code = ?", (code,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric type '{code}' not present in metric_types table.")
    return row[0]


def populate_trust_components(cur) -> None:
    """Populate trust_fund_components using diff_data.  We *derive* the fair-value
    from an arbitrary but fixed deposit base so that
        diff = fair_value − deposits
    still equals the real figure.
    """
    BASE_DEPOSIT = 500.0  # (USD millions). Chosen arbitrarily for all rows.

    for company, year, diff in diff_data:
        deposit = BASE_DEPOSIT
        fair_value = BASE_DEPOSIT + diff  # may be < deposit if diff negative
        cur.execute(
            """
            INSERT INTO trust_fund_components (company_id, year, fair_value, deposits)
            VALUES (?, ?, ?, ?)
            """,
            (company_id(cur, company), year, fair_value, deposit),
        )

    # Noise rows: add fabricated values for other companies / years so that an
    # agent is presented with a larger search space.
    random.seed(42)
    all_company_ids = [row[0] for row in cur.execute("SELECT id FROM companies").fetchall()]
    for cid in all_company_ids:
        for year in (1999, 2000, 2003):
            fair_value = random.uniform(400, 600)
            deposit = random.uniform(400, 600)
            cur.execute(
                """
                INSERT INTO trust_fund_components (company_id, year, fair_value, deposits)
                VALUES (?, ?, ?, ?)
                """,
                (cid, year, fair_value, deposit),
            )


def populate_noise_financial_metrics(cur) -> None:
    """Add completely irrelevant metrics so that a querying agent can get distracted."""
    rev_id = metric_type_id(cur, "REV")
    capex_id = metric_type_id(cur, "CAPEX")
    opex_id = metric_type_id(cur, "OPEX")

    random.seed(123)
    for c_id in [row[0] for row in cur.execute("SELECT id FROM companies").fetchall()]:
        for year in range(1998, 2005):
            cur.execute(
                "INSERT INTO financial_metrics (company_id, metric_type_id, year, value) VALUES (?, ?, ?, ?)",
                (c_id, rev_id, year, random.uniform(800, 2000)),
            )
            cur.execute(
                "INSERT INTO financial_metrics (company_id, metric_type_id, year, value) VALUES (?, ?, ?, ?)",
                (c_id, capex_id, year, random.uniform(100, 500)),
            )
            cur.execute(
                "INSERT INTO financial_metrics (company_id, metric_type_id, year, value) VALUES (?, ?, ?, ?)",
                (c_id, opex_id, year, random.uniform(300, 900)),
            )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str) -> None:
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) Create schema
    for ddl in SCHEMA_SQL.values():
        cur.execute(ddl)

    # 2) Populate baseline reference data
    insert_companies(cur)
    insert_metric_types(cur)

    # 3) Insert trust fund component figures (core + noise)
    populate_trust_components(cur)

    # 4) Populate other noisy metrics
    populate_noise_financial_metrics(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database should be written.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
