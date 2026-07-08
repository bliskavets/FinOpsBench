import argparse
import sqlite3
import random
from typing import List, Tuple

# ----------------------------------------------------------------------------
# Synthetic-data definitions
# ----------------------------------------------------------------------------

# The core information that is actually needed to answer the target question.
TRUE_USEFUL_LIVES: List[Tuple[str, int]] = [
    ("purchased technology", 6),
    ("customer contracts and relationships", 10),
    ("trademarks", 8),
    ("acquired rights to use technology", 8),
    ("localization", 1),
    ("other intangibles", 3),
]

# Some additional, irrelevant categories that act as distractors for the agent.
DISTRACTOR_CATEGORIES: List[str] = [
    "brand licensing agreements",
    "non-compete clauses",
    "patented manufacturing process",
    "subscriber lists",
    "distribution rights",
]

# For each category we will generate a few synthetic individual assets that
# belong to that category, so that the DB schema looks more realistic and the
# useful life must be obtained through a *join* rather than a single lookup.
ASSET_NAME_TEMPLATES = [
    "{cat} – asset {i}",
    "{cat} release {i}",
    "{cat} v{i}",
]

# ----------------------------------------------------------------------------
# Schema helpers
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create a more complex, multi-table schema for the augmented DB."""
    cur = conn.cursor()

    # Master list of intangible-asset *categories*.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT    NOT NULL UNIQUE
        );
        """
    )

    # Optional aliases that refer to a category (adds indirection).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS category_aliases (
            alias_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            alias_name    TEXT    NOT NULL,
            UNIQUE(category_id, alias_name),
            FOREIGN KEY(category_id) REFERENCES categories(category_id)
        );
        """
    )

    # Various statistics about the useful life for every category.  Only one
    # of the *stat_type*s is relevant for the question ("weighted_average").
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS useful_life_stats (
            stat_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            stat_type   TEXT    NOT NULL,           -- e.g. weighted_average, median, mode, …
            years       INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES categories(category_id),
            UNIQUE(category_id, stat_type)
        );
        """
    )

    # A table with individual intangible assets (mostly noise for the agent).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets (
            asset_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            asset_name   TEXT    NOT NULL,
            carrying_value_usd REAL,
            acquisition_date   TEXT,
            FOREIGN KEY(category_id) REFERENCES categories(category_id)
        );
        """
    )

    conn.commit()


# ----------------------------------------------------------------------------
# Data-population helpers
# ----------------------------------------------------------------------------

def _insert_categories(cur: sqlite3.Cursor) -> None:
    """Insert both the relevant and distractor categories into *categories*."""
    for cat, _ in TRUE_USEFUL_LIVES:
        cur.execute("INSERT OR IGNORE INTO categories(category_name) VALUES (?)", (cat,))
    for cat in DISTRACTOR_CATEGORIES:
        cur.execute("INSERT OR IGNORE INTO categories(category_name) VALUES (?)", (cat,))


def _insert_aliases(cur: sqlite3.Cursor) -> None:
    """Create a few random aliases that will be stored in *category_aliases*."""
    rows = cur.execute("SELECT category_id, category_name FROM categories").fetchall()
    for cat_id, cat_name in rows:
        # A trivial lowercase alias (useful for case-insensitive look-ups).
        alias = cat_name.lower()
        cur.execute(
            "INSERT OR IGNORE INTO category_aliases(category_id, alias_name) VALUES (?, ?)",
            (cat_id, alias),
        )
        # Maybe add an extra shortened alias for some categories.
        if " " in cat_name and random.random() < 0.5:
            short_alias = cat_name.split(" ")[0].lower()
            cur.execute(
                "INSERT OR IGNORE INTO category_aliases(category_id, alias_name) VALUES (?, ?)",
                (cat_id, short_alias),
            )


def _insert_useful_life_stats(cur: sqlite3.Cursor) -> None:
    """Populate *useful_life_stats* with both true and irrelevant statistics."""
    # First, handle the categories that matter for the task with the TRUE stats.
    for cat, true_years in TRUE_USEFUL_LIVES:
        cat_id = cur.execute(
            "SELECT category_id FROM categories WHERE category_name = ?", (cat,)
        ).fetchone()[0]
        # Insert the *weighted_average* figure that is required to answer.
        cur.execute(
            """
            INSERT OR IGNORE INTO useful_life_stats(category_id, stat_type, years)
            VALUES (?, 'weighted_average', ?)
            """,
            (cat_id, true_years),
        )
        # Insert a few bogus statistics (median, mode, etc.).
        for stat_type in ("median", "mode", "trimmed_mean"):
            bogus_years = max(1, int(round(random.gauss(true_years, 2))))
            cur.execute(
                "INSERT OR IGNORE INTO useful_life_stats(category_id, stat_type, years) VALUES (?, ?, ?)",
                (cat_id, stat_type, bogus_years),
            )

    # Now populate distractor categories entirely with bogus data.
    distractor_rows = cur.execute(
        "SELECT category_id FROM categories WHERE category_name IN (" + ",".join("?" * len(DISTRACTOR_CATEGORIES)) + ")",
        DISTRACTOR_CATEGORIES,
    ).fetchall()
    for (cat_id,) in distractor_rows:
        for stat_type in ("weighted_average", "median", "mode"):
            cur.execute(
                "INSERT OR IGNORE INTO useful_life_stats(category_id, stat_type, years) VALUES (?, ?, ?)",
                (cat_id, stat_type, random.randint(2, 15)),
            )


def _insert_individual_assets(cur: sqlite3.Cursor) -> None:
    """Generate a handful of individual intangible-asset rows as distracting data."""
    rows = cur.execute("SELECT category_id, category_name FROM categories").fetchall()
    for cat_id, cat_name in rows:
        for i in range(random.randint(1, 4)):
            tmpl = random.choice(ASSET_NAME_TEMPLATES)
            asset_name = tmpl.format(cat=cat_name.title(), i=i + 1)
            cur.execute(
                """
                INSERT INTO intangible_assets(category_id, asset_name, carrying_value_usd, acquisition_date)
                VALUES (?, ?, ?, ?)
                """,
                (
                    cat_id,
                    asset_name,
                    round(random.uniform(5_000, 500_000), 2),
                    f"20{random.randint(10, 23):02d}-0{random.randint(1, 9):02d}-15",
                ),
            )


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    _insert_categories(cur)
    _insert_aliases(cur)
    _insert_useful_life_stats(cur)
    _insert_individual_assets(cur)
    conn.commit()


# ----------------------------------------------------------------------------
# Entry-point
# ----------------------------------------------------------------------------

def main(output_path: str) -> None:
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
