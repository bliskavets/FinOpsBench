import argparse
import os
import sqlite3
from datetime import date


def create_connection(db_path: str):
    """Create (or replace) a SQLite database and return the connection."""
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    """Create a richer schema than the basic one, adding indirections and noise
    so that the path to the answer requires more hops.
    """
    cur = conn.cursor()

    # Top-level grouping for metrics (e.g. Investment-related, Operating, etc.)
    cur.execute(
        """
        CREATE TABLE metric_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Canonical list of metrics.  Each metric belongs to exactly one category.
    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT NOT NULL UNIQUE,
            category_id INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES metric_categories(id)
        );
        """
    )

    # Allow multiple aliases (alternative names) for the same metric.
    cur.execute(
        """
        CREATE TABLE metric_aliases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER NOT NULL,
            alias TEXT NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    # Master list of fiscal years so we can reference by ID.
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fy_year INTEGER NOT NULL UNIQUE,
            start_date TEXT,
            end_date TEXT
        );
        """
    )

    # Actual fact table with the amounts, now referencing both metric and year.
    cur.execute(
        """
        CREATE TABLE metric_facts (
            metric_id INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            source_note TEXT,
            PRIMARY KEY (metric_id, fiscal_year_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )

    # Additional table with quarterly data (noise – not used for the answer).
    cur.execute(
        """
        CREATE TABLE quarterly_metric_facts (
            metric_id INTEGER NOT NULL,
            fiscal_year_id INTEGER NOT NULL,
            fiscal_quarter INTEGER NOT NULL CHECK(fiscal_quarter BETWEEN 1 AND 4),
            amount_millions REAL NOT NULL,
            PRIMARY KEY (metric_id, fiscal_year_id, fiscal_quarter),
            FOREIGN KEY (metric_id) REFERENCES metrics(id),
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Populate the augmented schema with enough data – and extra distraction –
    for the agent to compute the correct answer (647) while navigating a more
    complex structure.
    """
    cur = conn.cursor()

    # 1. Insert categories
    categories = [
        "Investment Income",
        "Operating Results",
        "Liquidity",
    ]
    cat_id_map = {}
    for cat in categories:
        cur.execute("INSERT INTO metric_categories(category_name) VALUES (?)", (cat,))
        cat_id_map[cat] = cur.lastrowid

    # 2. Insert metrics (canonical names)
    metrics = {
        "interest income": "Investment Income",
        "other income (expense) net": "Investment Income",
        "total other income and expense": "Investment Income",
        # Additional noise metrics
        "net sales": "Operating Results",
        "operating income": "Operating Results",
        "cash and cash equivalents": "Liquidity",
    }
    metric_id_map = {}
    for metric_name, cat_name in metrics.items():
        cur.execute(
            "INSERT INTO metrics(metric_name, category_id) VALUES (?, ?)",
            (metric_name, cat_id_map[cat_name]),
        )
        metric_id_map[metric_name] = cur.lastrowid

    # 3. Insert aliases (for indirection). Only some have aliases to
    #    encourage the agent to discover canonical IDs when provided with an alias.
    aliases = [
        ("interest income", "investment yield"),
        ("total other income and expense", "other inc/exp total"),
    ]
    for canonical, alias in aliases:
        cur.execute(
            "INSERT INTO metric_aliases(metric_id, alias) VALUES (?, ?)",
            (metric_id_map[canonical], alias),
        )

    # 4. Insert fiscal years (2005-2009 to add irrelevant rows around the core 2006-2008 period)
    years = {
        2005: (date(2004, 9, 26), date(2005, 9, 24)),
        2006: (date(2005, 9, 25), date(2006, 9, 30)),
        2007: (date(2006, 10, 1), date(2007, 9, 29)),
        2008: (date(2007, 9, 30), date(2008, 9, 27)),
        2009: (date(2008, 9, 28), date(2009, 9, 26)),
    }
    fy_id_map = {}
    for yr, (start_dt, end_dt) in years.items():
        cur.execute(
            "INSERT INTO fiscal_years(fy_year, start_date, end_date) VALUES (?, ?, ?)",
            (yr, start_dt.isoformat(), end_dt.isoformat()),
        )
        fy_id_map[yr] = cur.lastrowid

    # 5. Insert metric facts.
    #    Interest income is our key metric; the rest is filler/noise.
    interest_income_values = {
        2005: 360,  # extra year (noise)
        2006: 394,
        2007: 647,  # THIS is the figure the agent must eventually output
        2008: 653,
        2009: 600,  # drop to mislead simple max-finders
    }
    other_income_values = {2006: -29, 2007: -48, 2008: -33}
    total_other_inc_exp_values = {2006: 365, 2007: 599, 2008: 620}

    # Helper to insert rows given a dict year→amount
    def insert_metric_values(metric_name: str, year_amount_map: dict):
        for yr, amount in year_amount_map.items():
            cur.execute(
                """
                INSERT INTO metric_facts(metric_id, fiscal_year_id, amount_millions, source_note)
                VALUES (?, ?, ?, ?)
                """,
                (
                    metric_id_map[metric_name],
                    fy_id_map[yr],
                    amount,
                    "synthetic",  # note field is filler
                ),
            )

    insert_metric_values("interest income", interest_income_values)
    insert_metric_values("other income (expense) net", other_income_values)
    insert_metric_values("total other income and expense", total_other_inc_exp_values)

    # Insert noise metrics (random synthetic numbers)
    import random

    for noise_metric in ["net sales", "operating income", "cash and cash equivalents"]:
        noise_dict = {yr: random.randint(100, 1000) * 10 for yr in years}
        insert_metric_values(noise_metric, noise_dict)

    # 6. Insert quarterly noise entries for interest income (not needed for answer)
    for yr in (2006, 2007, 2008):
        for q in range(1, 5):
            cur.execute(
                """
                INSERT INTO quarterly_metric_facts(metric_id, fiscal_year_id, fiscal_quarter, amount_millions)
                VALUES (?, ?, ?, ?)
                """,
                (
                    metric_id_map["interest income"],
                    fy_id_map[yr],
                    q,
                    # Simple split: annual total / 4 with tiny noise
                    round(interest_income_values[yr] / 4 + random.uniform(-2, 2), 2),
                ),
            )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
