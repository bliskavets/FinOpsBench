import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

################################################################################
# Synthetic *augmented* database generator
# ---------------------------------------
# This file builds a **richer schema** than the minimal DB created in the
# earlier steps.  The goal is to introduce additional indirection and "noise"
# so that an agent must reason through several hops to obtain the numbers
# needed to answer the question.
################################################################################

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper data ─ "ground-truth" slice that is *actually* needed for the task
# ---------------------------------------------------------------------------
COMPANY_TARGET_NAME = "Entergy Texas"
TARGET_YEARS = [2007, 2008]
TARGET_NET_REVENUE_VALUES = {
    2007: 442.3,
    2008: 440.9,
}
METRICS = [
    ("net_revenue", "Net Revenue, USD millions"),
    ("gross_revenue", "Gross Revenue, USD millions"),
    ("operating_income", "Operating Income, USD millions"),
]

# ---------------------------------------------------------------------------
# Random data helpers (to populate *irrelevant* but realistic looking rows)
# ---------------------------------------------------------------------------
RNG = random.Random(42)  # deterministic so tests are reproducible

OTHER_COMPANIES = [
    "Northwind Power", "Delta Energy", "Global Hydro", "Pacific Renewables",
    "Sun Valley Utilities", "Blue Ridge Electric"
]

OTHER_YEARS = [2006, 2007, 2008, 2009]


def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create tables for the augmented dataset."""

    # ---- company ----
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL
        );
        """
    )

    # ---- metric catalogue ----
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            code         TEXT UNIQUE NOT NULL,   -- e.g., "net_revenue"
            description  TEXT
        );
        """
    )

    # ---- fact table ----
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_fact (
            company_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            metric_id    INTEGER NOT NULL,
            value        REAL NOT NULL,          -- stored in *millions* of USD
            PRIMARY KEY (company_id, fiscal_year, metric_id),
            FOREIGN KEY (company_id) REFERENCES company(company_id),
            FOREIGN KEY (metric_id)  REFERENCES metric(metric_id)
        );
        """
    )


def _insert_companies(cur: sqlite3.Cursor) -> int:
    """Insert companies and return the *company_id* of Entergy Texas."""

    companies: List[str] = OTHER_COMPANIES + [COMPANY_TARGET_NAME]
    for name in companies:
        cur.execute("INSERT OR IGNORE INTO company (name) VALUES (?);", (name,))

    # Fetch the ID for the target company
    cur.execute("SELECT company_id FROM company WHERE name = ?;", (COMPANY_TARGET_NAME,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError("Failed to insert / retrieve target company id.")
    return int(row[0])


def _insert_metrics(cur: sqlite3.Cursor) -> dict:
    """Insert metric catalogue and return mapping from code → metric_id."""

    code_to_id = {}
    for code, desc in METRICS:
        cur.execute(
            "INSERT OR IGNORE INTO metric (code, description) VALUES (?, ?);",
            (code, desc),
        )
        cur.execute("SELECT metric_id FROM metric WHERE code = ?;", (code,))
        metric_id = int(cur.fetchone()[0])
        code_to_id[code] = metric_id
    return code_to_id


def _insert_noise_financials(
    cur: sqlite3.Cursor,
    metric_map: dict,
    company_ids: List[int],
) -> None:
    """Populate the fact table with *irrelevant* random data."""

    for cid in company_ids:
        for yr in OTHER_YEARS:
            for mcode in metric_map.keys():
                # Skip if we'll later insert the real data point to avoid clash
                if cid == company_ids[-1] and mcode == "net_revenue" and yr in TARGET_YEARS:
                    continue

                random_val = round(RNG.uniform(100, 900), 1)
                cur.execute(
                    """
                    INSERT OR IGNORE INTO financial_fact (company_id, fiscal_year, metric_id, value)
                    VALUES (?, ?, ?, ?);
                    """,
                    (cid, yr, metric_map[mcode], random_val),
                )


def _insert_target_net_revenue(
    cur: sqlite3.Cursor,
    company_id: int,
    metric_id: int,
) -> None:
    """Insert the *true* net-revenue values required for the task."""

    for yr, val in TARGET_NET_REVENUE_VALUES.items():
        cur.execute(
            """
            INSERT OR REPLACE INTO financial_fact (company_id, fiscal_year, metric_id, value)
            VALUES (?, ?, ?, ?);
            """,
            (company_id, yr, metric_id, val),
        )


def create_augmented_financial_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Build the augmented SQLite database."""

    # Ensure parent dirs exist
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1️⃣  Schema  ----------------------------------------------------------------
    _create_schema(cur)

    # 2️⃣  Dimension tables -------------------------------------------------------
    entergy_company_id = _insert_companies(cur)
    metric_code2id = _insert_metrics(cur)

    # 3️⃣  Random noise -----------------------------------------------------------
    # Fetch all company IDs (including Entergy) so we have the list handy
    cur.execute("SELECT company_id FROM company;")
    all_company_ids = [int(r[0]) for r in cur.fetchall()]
    _insert_noise_financials(cur, metric_code2id, all_company_ids)

    # 4️⃣  Ground-truth fact rows --------------------------------------------------
    _insert_target_net_revenue(cur, entergy_company_id, metric_code2id["net_revenue"])

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Command-line wrapper so the evaluator can call the generator.

    The harness will pass `--db_path synthetic_finance.db`.  We also keep the
    alias `--output` for backward-compat with earlier steps.
    """

    parser = argparse.ArgumentParser(description="Generate an **augmented** synthetic finance SQLite database.")
    parser.add_argument(
        "--db_path",
        "--output",  # legacy alias
        dest="db_path",
        default=DEFAULT_DB_PATH,
        help="Location where the SQLite file will be written.",
    )
    args = parser.parse_args()

    create_augmented_financial_db(args.db_path)


if __name__ == "__main__":
    main()
