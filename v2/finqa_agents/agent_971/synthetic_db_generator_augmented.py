import argparse
import random
import sqlite3
from pathlib import Path


###############################################################################
# Synthetic (augmented) finance DB generator                                  #
###############################################################################
# Compared with the minimal generator, this version deliberately introduces a
# more granular relational schema, extra tables, additional years, quarterly
# data and unrelated macro-economic figures so that the information relevant
# to the task is "hidden in plain sight" and requires multi-hop reasoning.
###############################################################################


# ---------------------------------------------------------------------------
# Helper functions                                                            
# ---------------------------------------------------------------------------

def _create_schema(cur):
    """Create all tables for the augmented database."""

    # Dimension tables -------------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS years")
    cur.execute(
        """
        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER UNIQUE NOT NULL
        )
        """
    )

    cur.execute("DROP TABLE IF EXISTS categories")
    cur.execute(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            grouping TEXT NOT NULL
        )
        """
    )

    # Fact tables ------------------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS financing_records")
    cur.execute(
        """
        CREATE TABLE financing_records (
            record_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            amount_unit TEXT NOT NULL DEFAULT 'USD million',
            source_doc TEXT,
            FOREIGN KEY (year_id) REFERENCES years(year_id),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        )
        """
    )

    # Quarterly table that is *not* needed for the final answer --------------
    cur.execute("DROP TABLE IF EXISTS quarterly_financing_records")
    cur.execute(
        """
        CREATE TABLE quarterly_financing_records (
            q_record_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            quarter TEXT CHECK(quarter IN ('Q1','Q2','Q3','Q4')),
            category_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(year_id),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        )
        """
    )

    # Completely unrelated distractor table ----------------------------------
    cur.execute("DROP TABLE IF EXISTS macro_indicators")
    cur.execute(
        """
        CREATE TABLE macro_indicators (
            indicator_id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER NOT NULL,
            indicator_name TEXT NOT NULL,
            indicator_value REAL NOT NULL
        )
        """
    )


def _insert_dimension_data(cur):
    """Populate years and categories dimension tables."""

    # Years we place in the DB (include extraneous ones)
    years = [2006, 2007, 2008, 2009, 2010]
    cur.executemany("INSERT INTO years (calendar_year) VALUES (?)", [(y,) for y in years])

    # Main categories that appear in the note
    base_categories = [
        ("securities purchased under resale agreements", "collateralized_financing"),
        ("securities borrowed", "collateralized_financing"),
        ("securities sold under repurchase agreements", "collateralized_financing"),
        ("securities loaned", "collateralized_financing"),
    ]
    # Add some irrelevant categories to make the schema look realistic
    noise_categories = [
        ("derivative assets", "trading"),
        ("cash equivalents", "liquidity"),
        ("goodwill", "intangible"),
    ]
    cur.executemany(
        "INSERT INTO categories (name, grouping) VALUES (?, ?)", base_categories + noise_categories
    )


def _lookup_year_id(cur, calendar_year: int) -> int:
    row = cur.execute("SELECT year_id FROM years WHERE calendar_year = ?", (calendar_year,)).fetchone()
    return row[0]


def _lookup_category_id(cur, category_name: str) -> int:
    row = cur.execute("SELECT category_id FROM categories WHERE name = ?", (category_name,)).fetchone()
    return row[0]


def _insert_financing_records(cur):
    """Insert yearly financing amounts (in millions)."""

    data_by_year = {
        2007: {
            "securities purchased under resale agreements": 169_305,
            "securities borrowed": 84_184,
            "securities sold under repurchase agreements": 126_098,
            "securities loaned": 10_922,
        },
        2008: {
            "securities purchased under resale agreements": 200_265,
            "securities borrowed": 124_000,
            "securities sold under repurchase agreements": 174_456,
            "securities loaned": 6_077,
        },
        # Some distractor data for additional years -------------------------
        2009: {
            "securities purchased under resale agreements": 95_000,
            "securities borrowed": 70_500,
            "securities sold under repurchase agreements": 110_000,
            "securities loaned": 7_300,
        },
    }

    for year, data in data_by_year.items():
        year_id = _lookup_year_id(cur, year)
        for cat_name, amount in data.items():
            cat_id = _lookup_category_id(cur, cat_name)
            cur.execute(
                """
                INSERT INTO financing_records (year_id, category_id, amount_millions, source_doc)
                VALUES (?, ?, ?, ?)
                """,
                (year_id, cat_id, amount, "Annual Report Note 14"),
            )


def _insert_quarterly_noise(cur):
    """Generate quarterly records for the same categories with random values."""
    quarters = ["Q1", "Q2", "Q3", "Q4"]
    random.seed(42)

    for year in [2007, 2008, 2009]:
        year_id = _lookup_year_id(cur, year)
        for cat_name in (
            "securities purchased under resale agreements",
            "securities borrowed",
            "securities sold under repurchase agreements",
            "securities loaned",
        ):
            cat_id = _lookup_category_id(cur, cat_name)
            # Fabricate four quarterly amounts that roughly sum to the yearly
            yearly_amount = cur.execute(
                "SELECT amount_millions FROM financing_records WHERE year_id = ? AND category_id = ?",
                (year_id, cat_id),
            ).fetchone()[0]
            remaining = yearly_amount
            quarterly = []
            for i in range(3):
                max_val = remaining - (3 - i)  # leave at least 1 for each remaining qtr
                val = random.uniform(0.15, 0.35) * yearly_amount  # random slice
                val = min(max_val, val)
                quarterly.append(round(val, 2))
                remaining -= val
            quarterly.append(round(remaining, 2))  # last quarter gets the remainder

            for q, amt in zip(quarters, quarterly):
                cur.execute(
                    """
                    INSERT INTO quarterly_financing_records (year_id, quarter, category_id, amount_millions)
                    VALUES (?, ?, ?, ?)
                    """,
                    (year_id, q, cat_id, amt),
                )


def _insert_macro_noise(cur):
    """Insert completely unrelated macro-economic indicators to distract agents."""
    indicators = [
        "GDP growth %",
        "Unemployment rate %",
        "CPI %",
        "Federal funds rate %",
    ]
    random.seed(123)
    for year in range(2006, 2011):
        for ind in indicators:
            value = round(random.uniform(0.5, 10.0), 2)
            cur.execute(
                "INSERT INTO macro_indicators (calendar_year, indicator_name, indicator_value) VALUES (?,?,?)",
                (year, ind, value),
            )


# ---------------------------------------------------------------------------
# Entry point                                                                 
# ---------------------------------------------------------------------------

def create_db(db_path: str):
    """Generate an augmented SQLite database at *db_path*."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_dimension_data(cur)
    _insert_financing_records(cur)
    _insert_quarterly_noise(cur)
    _insert_macro_noise(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
