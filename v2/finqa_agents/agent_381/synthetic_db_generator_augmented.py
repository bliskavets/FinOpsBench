import argparse
import random
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta


###############################################################################
# Synthetic *augmented* finance database generator                            #
#                                                                             #
# This generator creates a considerably more elaborate schema than the one    #
# produced in the "baseline" generator.  Multiple tables, foreign-keys and     #
# several kinds of distracting / irrelevant data are added so that an agent   #
# must traverse a slightly longer reasoning chain (potentially via helper     #
# tools) to ultimately discover the weighted-average useful life for          #
# "trademarks" and compute its average yearly amortisation rate.              #
###############################################################################

# ---------------------------------------------------------------------------
# Utility helpers                                                             
# ---------------------------------------------------------------------------

def _connect(db_path: str) -> sqlite3.Connection:
    """Create (or open) a connection to an SQLite database."""
    conn = sqlite3.connect(db_path)
    # Enforce foreign-key constraints.
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ---------------------------------------------------------------------------
# Schema definition                                                            
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Master list of asset categories (both tangible and intangible)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_categories (
            category_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name    TEXT NOT NULL UNIQUE,
            asset_type       TEXT NOT NULL CHECK(asset_type IN ('intangible', 'tangible'))
        );
        """
    )

    # Table that holds *metrics* for each category.  There can be multiple rows
    # per category (e.g., one for weighted-average useful life, one for
    # accumulated amortisation balance, etc.)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS category_metrics (
            metric_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id      INTEGER NOT NULL REFERENCES asset_categories(category_id) ON DELETE CASCADE,
            metric_name      TEXT NOT NULL,
            metric_value     REAL NOT NULL,
            metric_unit      TEXT NOT NULL,
            calculation_basis TEXT NOT NULL
        );
        """
    )

    # Aliases or alternative labels an analyst might use for a category.  This
    # table is *not* strictly necessary to answer the question, but its
    # presence makes the environment look more realistic and forces an agent
    # (or at least provides the opportunity) to perform an additional lookup.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS category_aliases (
            alias_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL REFERENCES asset_categories(category_id) ON DELETE CASCADE,
            alias_name    TEXT NOT NULL
        );
        """
    )

    # A red-herring table containing quarterly financial statement line items
    # that are *completely irrelevant* for this particular task.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_statements (
            statement_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            period_end     DATE NOT NULL,
            line_item      TEXT NOT NULL,
            amount_usd     REAL NOT NULL
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Seed data                                                                    
# ---------------------------------------------------------------------------

def _insert_asset_categories(conn: sqlite3.Connection):
    """Insert a mixture of intangible & tangible asset categories."""
    categories = [
        ("purchased technology", "intangible"),
        ("customer contracts and relationships", "intangible"),
        ("trademarks", "intangible"),  # <-- required category for the answer
        ("acquired rights to use technology", "intangible"),
        ("localization", "intangible"),
        ("other intangibles", "intangible"),
        # Tangible asset distractions
        ("buildings", "tangible"),
        ("machinery", "tangible"),
        ("office furniture", "tangible"),
        ("leasehold improvements", "tangible"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO asset_categories (category_name, asset_type) VALUES (?, ?);",
        categories,
    )
    conn.commit()


def _insert_category_metrics(conn: sqlite3.Connection):
    """Populate the table with weighted-average useful life (years) for each category."""
    # Mapping category_name -> useful life (years)
    useful_life_map = {
        "purchased technology": 6,
        "customer contracts and relationships": 10,
        "trademarks": 7,  # critical row!
        "acquired rights to use technology": 9,
        "localization": 1,
        "other intangibles": 3,
        # Tangible categories (distractors)
        "buildings": 30,
        "machinery": 12,
        "office furniture": 7,
        "leasehold improvements": 15,
    }

    cur = conn.cursor()
    for cat_name, life in useful_life_map.items():
        # Retrieve FK for the category
        cur.execute("SELECT category_id FROM asset_categories WHERE category_name = ?;", (cat_name,))
        cat_id = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO category_metrics (category_id, metric_name, metric_value, metric_unit, calculation_basis)
            VALUES (?, 'weighted_average_useful_life', ?, 'years', 'company_reported');
            """,
            (cat_id, life),
        )

    conn.commit()


def _insert_aliases(conn: sqlite3.Connection):
    """Insert some alternative names to make lookups a bit more involved."""
    aliases = {
        "purchased technology": ["acquired tech"],
        "customer contracts and relationships": ["client relationships"],
        "trademarks": ["brand names", "TM"],
        "acquired rights to use technology": ["licensed technology"],
        "localization": ["l10n"],
        "other intangibles": ["misc intangible"],
    }
    cur = conn.cursor()
    for cat_name, alias_list in aliases.items():
        # Get FK
        cur.execute("SELECT category_id FROM asset_categories WHERE category_name = ?;", (cat_name,))
        cat_id = cur.fetchone()[0]
        for alias in alias_list:
            cur.execute(
                "INSERT INTO category_aliases (category_id, alias_name) VALUES (?, ?);",
                (cat_id, alias),
            )
    conn.commit()


def _insert_fake_financials(conn: sqlite3.Connection):
    """Populate the red-herring financial_statements table with random quarterly data."""
    # Generate 12 quarters worth of data for 3 line items to add noise.
    end_date = datetime(2023, 12, 31)
    cur = conn.cursor()
    line_items = ["revenue", "operating_expense", "net_income"]
    for q in range(12):
        period_end = end_date - timedelta(days=90 * q)
        for li in line_items:
            amount = random.uniform(50_000_000, 500_000_000)
            cur.execute(
                "INSERT INTO financial_statements (period_end, line_item, amount_usd) VALUES (?, ?, ?);",
                (period_end.date().isoformat(), li, amount),
            )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry-point                                                             
# ---------------------------------------------------------------------------

def generate_augmented_db(db_path: str):
    # Ensure parent directories exist.
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = _connect(db_path)
    try:
        _create_schema(conn)
        _insert_asset_categories(conn)
        _insert_category_metrics(conn)
        _insert_aliases(conn)
        _insert_fake_financials(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written.",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
