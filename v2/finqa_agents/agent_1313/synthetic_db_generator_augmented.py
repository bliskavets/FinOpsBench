import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
This script creates an augmented synthetic finance SQLite database that is
considerably more complex than the original.  
We split dimensional data into multiple tables and add a handful of unrelated
(noisy) entities so that agents must follow a multi-hop path to discover the
needed cumulative-return values.

Schema (star-like):

1. company_metadata
   * id (PK)
   * name – full legal name or index name (lower-cased for uniqueness)
   * ticker – NULL for an index (or when unknown)
   * category – "company" | "index"

2. date_dimension
   * id (PK)
   * date_code – e.g. "12/07"
   * year – integer (2002-2007)
   * month – integer (always 12 for this dataset but may vary for noise rows)

3. performance_returns_facts
   * company_id (FK → company_metadata.id)
   * date_id   (FK → date_dimension.id)
   * cumulative_return – REAL
   * PRIMARY KEY (company_id, date_id)

4. index_composition   (noise / trap)
   * index_id   (FK → company_metadata.id – must refer to a row with category="index")
   * component_company_id (FK → company_metadata.id – refers to category="company")

5. news_articles   (pure noise)
   * id (PK)
   * company_id (nullable FK to company_metadata) – company the article is about
   * title, body, published_at – simple text

Only tables 1-3 are required to obtain the correct answer but all tables are
created so that agents see more surface area and potential distractors.
"""

# ---------------------------------------------------------------------------
# Canonical dataset – core rows actually needed for the task
# ---------------------------------------------------------------------------
CORE_DATA = {
    "e*trade financial corporation": {
        "ticker": "ETFC",
        "category": "company",
        "returns": {
            "12/02": 100.00,
            "12/03": 260.29,
            "12/04": 307.61,
            "12/05": 429.22,
            "12/06": 461.32,
            "12/07": 73.05,
        },
    },
    "s&p 500": {
        "ticker": None,
        "category": "index",
        "returns": {
            "12/02": 100.00,
            "12/03": 128.68,
            "12/04": 142.69,
            "12/05": 149.70,
            "12/06": 173.34,
            "12/07": 182.87,
        },
    },
    "s&p super cap diversified financials": {
        "ticker": None,
        "category": "index",
        "returns": {
            "12/02": 100.00,
            "12/03": 139.29,
            "12/04": 156.28,
            "12/05": 170.89,
            "12/06": 211.13,
            "12/07": 176.62,
        },
    },
}

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_metadata (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL UNIQUE,
            ticker   TEXT,
            category TEXT CHECK(category IN ('company', 'index')) NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS date_dimension (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            date_code TEXT NOT NULL UNIQUE,
            year      INTEGER NOT NULL,
            month     INTEGER NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS performance_returns_facts (
            company_id        INTEGER NOT NULL,
            date_id           INTEGER NOT NULL,
            cumulative_return REAL NOT NULL,
            PRIMARY KEY (company_id, date_id),
            FOREIGN KEY(company_id) REFERENCES company_metadata(id),
            FOREIGN KEY(date_id)    REFERENCES date_dimension(id)
        );
        """
    )

    # Noise tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS index_composition (
            index_id            INTEGER NOT NULL,
            component_company_id INTEGER NOT NULL,
            FOREIGN KEY(index_id)             REFERENCES company_metadata(id),
            FOREIGN KEY(component_company_id) REFERENCES company_metadata(id)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS news_articles (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER,
            title         TEXT,
            body          TEXT,
            published_at  TEXT,
            FOREIGN KEY(company_id) REFERENCES company_metadata(id)
        );
        """
    )
    conn.commit()


def _insert_core_companies(conn: sqlite3.Connection):
    cur = conn.cursor()
    for name, meta in CORE_DATA.items():
        cur.execute(
            "INSERT INTO company_metadata (name, ticker, category) VALUES (?, ?, ?);",
            (name.lower(), meta["ticker"], meta["category"]),
        )
    conn.commit()


def _insert_noise_companies(conn: sqlite3.Connection):
    """Insert a handful of random extra companies to add distractors."""
    cur = conn.cursor()
    extras = [
        ("alpha technologies inc.", "ALPH", "company"),
        ("beta global holdings", "BETA", "company"),
        ("gamma diversified index", None, "index"),
        ("e*trade group", "ETGP", "company"),  # purposely similar name
    ]
    for name, ticker, cat in extras:
        cur.execute(
            "INSERT INTO company_metadata (name, ticker, category) VALUES (?, ?, ?);",
            (name.lower(), ticker, cat),
        )
    conn.commit()


def _insert_date_dimension(conn: sqlite3.Connection):
    cur = conn.cursor()

    # derive date codes from CORE_DATA plus some noise months/years
    date_codes = set()
    for meta in CORE_DATA.values():
        date_codes.update(meta["returns"].keys())
    # Add noise date codes
    date_codes.update(["06/01", "03/99", "09/08"])  # irrelevant rows

    for dc in sorted(date_codes):
        try:
            month, year_suffix = dc.split("/")
            year = 2000 + int(year_suffix)
        except ValueError:
            # fallback for malformed code – skip
            continue
        cur.execute(
            "INSERT INTO date_dimension (date_code, year, month) VALUES (?, ?, ?);",
            (dc, year, int(month)),
        )
    conn.commit()


def _fetch_id(cur: sqlite3.Cursor, table: str, key_col: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {key_col} = ?;", (value,))
    row = cur.fetchone()
    return row[0] if row else None


def _insert_performance_facts(conn: sqlite3.Connection):
    cur = conn.cursor()

    # map date_code → id
    cur.execute("SELECT id, date_code FROM date_dimension;")
    date_map = {dc: _id for _id, dc in cur.fetchall()}

    # for each company & each date insert fact
    for comp_name, meta in CORE_DATA.items():
        comp_id = _fetch_id(cur, "company_metadata", "name", comp_name.lower())
        for dc, value in meta["returns"].items():
            date_id = date_map.get(dc)
            if date_id is None:
                continue
            cur.execute(
                """
                INSERT OR IGNORE INTO performance_returns_facts
                (company_id, date_id, cumulative_return)
                VALUES (?, ?, ?);
                """,
                (comp_id, date_id, value),
            )

    # Also generate random returns for noise companies at random dates
    random.seed(42)
    cur.execute("SELECT id FROM company_metadata WHERE category='company' AND ticker IS NOT NULL;")
    noise_company_ids = [row[0] for row in cur.fetchall() if row[0] not in []]

    dc_ids = list(date_map.values())
    for comp_id in noise_company_ids:
        for date_id in random.sample(dc_ids, k=min(4, len(dc_ids))):
            value = round(random.uniform(50.0, 500.0), 2)
            cur.execute(
                "INSERT OR IGNORE INTO performance_returns_facts (company_id, date_id, cumulative_return) VALUES (?, ?, ?);",
                (comp_id, date_id, value),
            )

    conn.commit()


def _insert_index_composition(conn: sqlite3.Connection):
    """Create arbitrary mappings between indices and companies (noise)."""
    cur = conn.cursor()
    cur.execute("SELECT id FROM company_metadata WHERE category='index';")
    index_ids = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT id FROM company_metadata WHERE category='company';")
    company_ids = [r[0] for r in cur.fetchall()]

    random.seed(123)
    rows = set()
    for idx in index_ids:
        comps_for_idx = random.sample(company_ids, k=min(3, len(company_ids)))
        for cid in comps_for_idx:
            rows.add((idx, cid))

    cur.executemany("INSERT INTO index_composition (index_id, component_company_id) VALUES (?, ?);", list(rows))
    conn.commit()


def _insert_news_articles(conn: sqlite3.Connection):
    cur = conn.cursor()
    sample_articles = [
        ("market rally continues", "stocks are up across the board..."),
        ("financials under pressure", "banking sector sees a pullback today..."),
        ("e*trade launches new platform", "the online broker announced a new trading interface..."),
    ]
    cur.execute("SELECT id, name FROM company_metadata;")
    all_companies = cur.fetchall()
    random.seed(99)
    for title, body in sample_articles:
        comp_id, _ = random.choice(all_companies)
        published_at = datetime.utcnow().isoformat()
        cur.execute(
            "INSERT INTO news_articles (company_id, title, body, published_at) VALUES (?, ?, ?, ?);",
            (comp_id, title, body, published_at),
        )
    conn.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB should be stored",
    )
    args = parser.parse_args()

    # If the file exists, remove it to start clean (easier for re-runs)
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        _create_schema(conn)
        _insert_core_companies(conn)
        _insert_noise_companies(conn)
        _insert_date_dimension(conn)
        _insert_performance_facts(conn)
        _insert_index_composition(conn)
        _insert_news_articles(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
