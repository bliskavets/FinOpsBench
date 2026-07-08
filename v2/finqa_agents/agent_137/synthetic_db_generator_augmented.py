import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# ---------------------------------------------------------------------------
# This script produces a more elaborate SQLite database than the initial
# version.  The goal is to keep the essential data required to answer the task
# while adding extra structure, relationships and “noise” that can potentially
# mis-lead a naïve agent implementation.  Concretely it now contains:
#
#   1.  derivative_categories  – master list of derivative types.
#   2.  derivative_receivables – monetary amounts per category & year.
#   3.  currency_mapping       – shows what currency code belongs to each row.
#   4.  yearly_category_alias  – aliases (different naming conventions) that
#                                 must be resolved when querying data.
#
# Only a subset of this schema is strictly needed for the correct answer, but
# the extra indirection forces the agent (or its tool layer) to take multiple
# hops.
# ---------------------------------------------------------------------------


###############################################################################
# Helper functions
###############################################################################

def _exec(cur: sqlite3.Cursor, sql: str, params: tuple | None = None):
    """Thin wrapper that executes a statement and swallows any existing table."""
    cur.execute(sql, params or ())


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -- DROP ----------------------------------------------------------------
    _exec(cur, "DROP TABLE IF EXISTS yearly_category_alias;")
    _exec(cur, "DROP TABLE IF EXISTS currency_mapping;")
    _exec(cur, "DROP TABLE IF EXISTS derivative_receivables;")
    _exec(cur, "DROP TABLE IF EXISTS derivative_categories;")

    # -- CREATE --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE derivative_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            asset_class TEXT NOT NULL   -- e.g. FX, Rates, Credit, Equities
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE derivative_receivables (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            value_million REAL    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES derivative_categories(id)
        );
        """
    )

    # Maps each receivable row to a currency.  This is *irrelevant* for the
    # final answer because all rows use USD, but adds another join-hop.
    cur.execute(
        """
        CREATE TABLE currency_mapping (
            receivable_id INTEGER PRIMARY KEY,
            currency_code TEXT NOT NULL,
            FOREIGN KEY (receivable_id) REFERENCES derivative_receivables(id)
        );
        """
    )

    # Aliases for category names that may vary year-over-year (noise table).
    cur.execute(
        """
        CREATE TABLE yearly_category_alias (
            year         INTEGER NOT NULL,
            alias_name   TEXT    NOT NULL,
            category_id  INTEGER NOT NULL,
            PRIMARY KEY (year, alias_name),
            FOREIGN KEY (category_id) REFERENCES derivative_categories(id)
        );
        """
    )

    # -- INSERT DATA ---------------------------------------------------------
    # 1) derivative_categories master data
    categories = [
        ("Interest Rate", "Rates"),
        ("Credit Derivatives", "Credit"),
        ("Foreign Exchange", "FX"),
        ("Equity", "Equities"),
        ("Commodity", "Commodities"),
        # some decoys
        ("Municipal", "Rates"),
        ("Exotic Options", "FX"),
        ("Structured Credit", "Credit"),
    ]
    cur.executemany("INSERT INTO derivative_categories (name, asset_class) VALUES (?, ?);", categories)

    # Build a helper to get IDs back
    cur.execute("SELECT id, name FROM derivative_categories;")
    cat_id_by_name = {name: cid for cid, name in cur.fetchall()}

    # 2) derivative_receivables core dataset (values in millions USD)
    receivable_rows = [
        # ----- REQUIRED rows for the task -----
        (cat_id_by_name["Foreign Exchange"], 2016, 23271.0),
        (cat_id_by_name["Foreign Exchange"], 2015, 17177.0),
        # ----- Padding / distractor rows -----
        (cat_id_by_name["Foreign Exchange"], 2014, 19033.0),
        (cat_id_by_name["Foreign Exchange"], 2017, 21011.0),
        (cat_id_by_name["Interest Rate"],    2016, 28302.0),
        (cat_id_by_name["Interest Rate"],    2015, 26363.0),
        (cat_id_by_name["Credit Derivatives"], 2016, 1294.0),
        (cat_id_by_name["Credit Derivatives"], 2015, 1423.0),
        (cat_id_by_name["Equity"],           2016, 4939.0),
        (cat_id_by_name["Equity"],           2015, 5529.0),
        (cat_id_by_name["Commodity"],        2016, 6272.0),
        (cat_id_by_name["Commodity"],        2015, 9185.0),
        # Extra decoy: Exotic options large values
        (cat_id_by_name["Exotic Options"],   2016, 99999.0),
        (cat_id_by_name["Exotic Options"],   2015, 88888.0),
    ]
    cur.executemany(
        "INSERT INTO derivative_receivables (category_id, year, value_million) VALUES (?,?,?);",
        receivable_rows,
    )

    # 3) currency_mapping – all USD, but include some EUR to mislead
    cur.execute("SELECT id FROM derivative_receivables;")
    all_recv_ids = [row[0] for row in cur.fetchall()]

    mapping_rows = []
    for rid in all_recv_ids:
        # put a few rows as EUR on purpose (noise)
        currency = "EUR" if rid % 7 == 0 else "USD"
        mapping_rows.append((rid, currency))
    cur.executemany("INSERT INTO currency_mapping (receivable_id, currency_code) VALUES (?,?);", mapping_rows)

    # 4) yearly_category_alias – portraying naming inconsistencies
    alias_rows = [
        (2016, "FX",     cat_id_by_name["Foreign Exchange"]),
        (2015, "FX",     cat_id_by_name["Foreign Exchange"]),
        (2016, "Rates",  cat_id_by_name["Interest Rate"]),
        (2015, "Rates",  cat_id_by_name["Interest Rate"]),
        (2016, "Commod", cat_id_by_name["Commodity"]),
        (2015, "Commod", cat_id_by_name["Commodity"]),
    ]
    cur.executemany(
        "INSERT INTO yearly_category_alias (year, alias_name, category_id) VALUES (?,?,?);",
        alias_rows,
    )

    # Commit & close
    conn.commit()
    conn.close()


###############################################################################
# Entry point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure target directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    build_database(args.output)
    print(f"Augmented synthetic database has been created at: {args.output}")


if __name__ == "__main__":
    main()
