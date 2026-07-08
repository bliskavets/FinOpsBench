import argparse
import random
import sqlite3
from pathlib import Path

"""Augmented synthetic DB generator.

We keep the *true* data needed to solve the target question, but we scatter it
across a more elaborate relational schema and add plenty of distracting rows /
columns so that an agent is forced to follow a longer reasoning chain.

Schema
======
1. categories(
        id INTEGER PRIMARY KEY,
        name TEXT UNIQUE NOT NULL,
        parent_category TEXT
   )

2. category_aliases(
        alias TEXT PRIMARY KEY,
        category_id INTEGER REFERENCES categories(id)
   )
   – allows many user-facing spellings of the same category.

3. sales(
        year INTEGER,
        category_id INTEGER,
        metric TEXT,                 -- e.g. "net_sales_thousands"
        amount INTEGER,
        PRIMARY KEY (year, category_id, metric)
   )
   – stores not only the metric we care about but also some decoys
     (e.g. "returns", "markdowns") to increase noise.

4. revenue_components(
        year INTEGER,
        component TEXT,              -- e.g. "net_sales_thousands", "license_revenues_thousands"
        amount INTEGER,
        PRIMARY KEY (year, component)
   )

The *true* numbers taken from the disclosure snippet are:
    Men net sales (2006):               255,681 (in thousands)
    Total net revenues  (2006):         430,689 (in thousands)
    License revenues     (2006):         15,697 (in thousands)
The total net revenues figure is **redundant** – it can be obtained either
from the revenue_components table (summing the two components) *or* directly
from a pre-calculated row in revenue_components (component == "total").

Everything else that gets inserted is merely realistic noise.
"""

###############################################################################
# TRUE DATA CONSTANTS
###############################################################################

TRUE_NUMBERS = {
    "men_net_sales_2006": 255_681,
    "total_net_revenues_2006": 430_689,
    "license_revenues_2006": 15_697,
}

###############################################################################
# HELPER FUNCTIONS
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            parent_category TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS category_aliases (
            alias TEXT PRIMARY KEY,
            category_id INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sales (
            year INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            amount INTEGER NOT NULL,
            PRIMARY KEY (year, category_id, metric),
            FOREIGN KEY(category_id) REFERENCES categories(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_components (
            year INTEGER NOT NULL,
            component TEXT NOT NULL,
            amount INTEGER NOT NULL,
            PRIMARY KEY (year, component)
        )
        """
    )

    conn.commit()


def seed_categories(conn: sqlite3.Connection):
    cur = conn.cursor()

    categories = [
        (1, "Men", "Apparel"),
        (2, "Women", "Apparel"),
        (3, "Youth", "Apparel"),
        (4, "Footwear", None),
        (5, "Accessories", None),
        (6, "Golf", "Sport"),  # noise categories
        (7, "Outdoor", "Sport"),
    ]
    cur.executemany("INSERT OR IGNORE INTO categories(id, name, parent_category) VALUES (?, ?, ?)", categories)

    # Alias mapping intentionally contains upper/lower case and punctuation noise.
    aliases = [
        ("men", 1),
        ("Men's", 1),
        ("MEN", 1),
        ("women", 2),
        ("Women’s", 2),
        ("youth", 3),
        ("Kids", 3),
    ]
    cur.executemany("INSERT OR IGNORE INTO category_aliases(alias, category_id) VALUES (?, ?)", aliases)

    conn.commit()


def seed_sales_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    def random_noise():
        return random.randint(5_000, 200_000)

    # True row we care about
    important_rows = [
        (2006, 1, "net_sales_thousands", TRUE_NUMBERS["men_net_sales_2006"]),
    ]

    # Add net sales for other categories / years (noise)
    noise_rows = []
    for year in (2005, 2006, 2007):
        for cat_id in range(1, 8):
            if (year, cat_id, "net_sales_thousands") == important_rows[0][:3]:
                continue  # already present
            noise_rows.append((year, cat_id, "net_sales_thousands", random_noise()))
            # Add some additional bogus metrics
            noise_rows.append((year, cat_id, "returns_thousands", random_noise() // 10))
            noise_rows.append((year, cat_id, "markdowns_thousands", random_noise() // 20))

    cur.executemany(
        "INSERT OR REPLACE INTO sales(year, category_id, metric, amount) VALUES (?, ?, ?, ?)",
        important_rows + noise_rows,
    )

    conn.commit()


def seed_revenue_components(conn: sqlite3.Connection):
    cur = conn.cursor()

    # True components we will ultimately need.
    true_rows = [
        (2006, "net_sales_thousands", 414_992),  # row as per disclosure
        (2006, "license_revenues_thousands", TRUE_NUMBERS["license_revenues_2006"]),
        (2006, "total_net_revenues_thousands", TRUE_NUMBERS["total_net_revenues_2006"]),
    ]

    # Noise components for other years or irrelevant components.
    noise_rows = []
    for year in (2005, 2007):
        noise_rows.append((year, "net_sales_thousands", random.randint(250_000, 500_000)))
        noise_rows.append((year, "license_revenues_thousands", random.randint(5_000, 30_000)))
        noise_rows.append((year, "total_net_revenues_thousands", random.randint(300_000, 600_000)))
        noise_rows.append((year, "other_income_thousands", random.randint(1_000, 20_000)))

    cur.executemany(
        "INSERT OR REPLACE INTO revenue_components(year, component, amount) VALUES (?, ?, ?)",
        true_rows + noise_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_categories(conn)
        seed_sales_data(conn)
        seed_revenue_components(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
