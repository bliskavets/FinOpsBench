import argparse
import sqlite3
import random


def create_augmented_database(db_path: str):
    """Create a richer synthetic finance database that still contains
    all the information required to answer the original question but
    introduces extra noise and indirection.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables (if any) so the script is idempotent
    for tbl in [
        "property_detail",
        "region_communities",
        "category_aliases",
        "community_metrics",
        "community_category",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")

    # ------------------------------------------------------------------
    # Core schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE community_category (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL          -- e.g. consolidated, total
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE community_metrics (
            category_id  INTEGER NOT NULL,
            metric_name  TEXT    NOT NULL,        -- e.g. communities, units
            metric_value INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES community_category(id)
        )
        """
    )

    # Helpful / sometimes-confusing look-up table for aliases
    cur.execute(
        """
        CREATE TABLE category_aliases (
            alias        TEXT PRIMARY KEY,
            category_id  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES community_category(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Distraction / noise tables (not required for the final answer)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE region_communities (
            region       TEXT,
            category_id  INTEGER,
            communities  INTEGER,
            FOREIGN KEY (category_id) REFERENCES community_category(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE property_detail (
            property_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER,
            region       TEXT,
            units        INTEGER,
            FOREIGN KEY (category_id) REFERENCES community_category(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate core tables with *real* data required to answer the task
    # ------------------------------------------------------------------
    categories = [
        "consolidated",
        "unconsolidated",
        "total",
        "joint venture",   # noise
        "held for sale",   # noise
    ]

    cat_id: dict[str, int] = {}
    for cat in categories:
        cur.execute("INSERT INTO community_category(name) VALUES (?)", (cat,))
        cat_id[cat] = cur.lastrowid

    metrics_rows = [
        ("consolidated",    "communities", 303),
        ("consolidated",    "units",       100595),
        ("unconsolidated",  "communities", 1),
        ("unconsolidated",  "units",       269),
        ("total",           "communities", 304),
        ("total",           "units",       100864),
        # Additional categories that are irrelevant for the current task
        ("joint venture",   "communities", 12),
        ("joint venture",   "units",       3500),
        ("held for sale",   "communities", 5),
        ("held for sale",   "units",       1500),
    ]

    cur.executemany(
        """
        INSERT INTO community_metrics (category_id, metric_name, metric_value)
        VALUES ((SELECT id FROM community_category WHERE name = ?), ?, ?)
        """,
        metrics_rows,
    )

    # Aliases for extra indirection
    alias_rows = [
        ("Consolidated", cat_id["consolidated"]),
        ("TOTAL",        cat_id["total"]),
        ("JV",           cat_id["joint venture"]),
    ]
    cur.executemany(
        "INSERT INTO category_aliases(alias, category_id) VALUES (?, ?)",
        alias_rows,
    )

    # ------------------------------------------------------------------
    # Populate distraction tables with randomly generated noise
    # ------------------------------------------------------------------
    regions = ["South", "Mid-Atlantic", "Southwest", "Midwest"]

    # Random per-region community counts (irrelevant)
    for cat in ["consolidated", "joint venture", "held for sale"]:
        for region in regions:
            cur.execute(
                "INSERT INTO region_communities(region, category_id, communities) VALUES (?,?,?)",
                (region, cat_id[cat], random.randint(1, 120)),
            )

    # Random property level data (pure noise)
    for _ in range(800):
        cat = random.choice(categories)
        region = random.choice(regions)
        units = random.randint(40, 600)
        cur.execute(
            "INSERT INTO property_detail(category_id, region, units) VALUES (?,?,?)",
            (cat_id[cat], region, units),
        )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------
# Entry-point helper so the script can be called directly.
# ----------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic SQLite DB for finance scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
