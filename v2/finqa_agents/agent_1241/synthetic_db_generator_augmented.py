import argparse
import os
import sqlite3
from datetime import date

# -----------------------------------------------------------------------------
# Synthetic database *augmented* version.
# The goal is to keep the core information required to answer the question,
# but bury it in a richer relational structure that contains distractors and
# forces the agent/tool-writer to perform multi-hop reasoning (joins & filters).
# -----------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Return a connection to *db_path* (deleting any existing file first)."""
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Reference / dimension tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS award_categories;
        DROP TABLE IF EXISTS award_actions;
        DROP TABLE IF EXISTS award_records;
        DROP TABLE IF EXISTS share_price_history;   -- purely a distractor
        
        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL,
            date_start TEXT NOT NULL,
            date_end   TEXT NOT NULL
        );

        CREATE TABLE award_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE award_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            verbose_name TEXT
        );

        -- Fact table that stores the actual figures (in thousands of shares)
        CREATE TABLE award_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            action_id       INTEGER NOT NULL,
            shares_thousands REAL NOT NULL,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY(category_id)     REFERENCES award_categories(id),
            FOREIGN KEY(action_id)       REFERENCES award_actions(id)
        );

        -- An entirely irrelevant table – will *look* useful but is not
        CREATE TABLE share_price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_date TEXT NOT NULL,
            share_price   REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_reference_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Fiscal years 2011-2015
    years = [(year, date(year, 1, 1).isoformat(), date(year, 12, 31).isoformat()) for year in range(2011, 2016)]
    cur.executemany("INSERT INTO fiscal_years (year, date_start, date_end) VALUES (?,?,?);", years)

    # Award categories – we add extra categories to confuse the agent.
    categories = [
        ("non-vested performance awards", "Performance awards that have not yet vested"),
        ("vested performance awards", "Already-vested performance awards"),
        ("rsus", "Restricted stock units"),
        ("sars", "Stock appreciation rights"),
    ]
    cur.executemany("INSERT INTO award_categories (name, description) VALUES (?,?);", categories)

    # Actions. The `code` column will be used in the fact table, so the agent has
    # to map high-level concepts (beginning / end) onto these codes.
    actions = [
        ("beginning_of_year", "Balance at the start of the fiscal year"),
        ("granted", "Awards granted during year"),
        ("vested", "Awards that vested"),
        ("cancellations", "Awards cancelled/forfeited"),
        ("end_of_year", "Balance at year end"),
    ]
    cur.executemany("INSERT INTO award_actions (code, verbose_name) VALUES (?,?);", actions)
    conn.commit()


def _id_lookup(cur: sqlite3.Cursor, table: str, key_col: str, key_val):
    """Utility to fetch the surrogate key ID for *key_val* from *table*."""
    cur.execute(f"SELECT id FROM {table} WHERE {key_col} = ? LIMIT 1;", (key_val,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Value '{key_val}' not found in {table}.{key_col}")
    return int(row[0])


def populate_fact_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper lambdas to reduce boilerplate when inserting rows
    fy_id = lambda y: _id_lookup(cur, "fiscal_years", "year", y)
    cat_id = lambda name: _id_lookup(cur, "award_categories", "name", name)
    act_id = lambda code: _id_lookup(cur, "award_actions", "code", code)

    # Core data needed to answer the question (2013 non-vested beginning/end)
    core_rows = [
        # fiscal_year  category                          action           shares(k)
        (2013, "non-vested performance awards", "beginning_of_year", 509.0),
        (2013, "non-vested performance awards", "end_of_year",       381.0),
    ]

    # Additional realistic, but irrelevant rows – many more entries that could
    # distract a naïve agent (or a poorly designed tool set).
    noise_rows = [
        (2013, "non-vested performance awards", "granted",           180.0),
        (2013, "non-vested performance awards", "vested",           -306.0),
        (2013, "non-vested performance awards", "cancellations",      -2.0),
        (2013, "rsus",                        "beginning_of_year",   800.0),
        (2013, "rsus",                        "granted",             95.0),
        (2013, "rsus",                        "end_of_year",        820.0),
        (2012, "non-vested performance awards", "beginning_of_year",  600.0),
        (2012, "non-vested performance awards", "end_of_year",        509.0),
        (2014, "non-vested performance awards", "beginning_of_year",  381.0),
        (2014, "non-vested performance awards", "end_of_year",        400.0),
        (2011, "sars", "granted", 100.0),  # mixing different category
    ]

    rows_to_insert = core_rows + noise_rows

    rows_with_ids = [
        (
            fy_id(year),
            cat_id(category),
            act_id(action),
            shares
        )
        for year, category, action, shares in rows_to_insert
    ]

    cur.executemany(
        """
        INSERT INTO award_records (
            fiscal_year_id, category_id, action_id, shares_thousands
        ) VALUES (?,?,?,?);
        """,
        rows_with_ids,
    )
    conn.commit()

    # Populate the share_price_history table with bogus data (pure distractor)
    price_rows = [
        (date(2013, 1, 2).isoformat(), 70.5),
        (date(2013, 12, 31).isoformat(), 88.3),
        (date(2012, 12, 31).isoformat(), 65.0),
    ]
    cur.executemany(
        "INSERT INTO share_price_history (calendar_date, share_price) VALUES (?,?);",
        price_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB path")
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        init_schema(conn)
        populate_reference_data(conn)
        populate_fact_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
