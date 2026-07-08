import argparse
import sqlite3
import random
import datetime

"""
Augmented synthetic DB generator.

Goals of the augmented version:
1.  Keep the information that is strictly necessary to answer the question
    (the 2015 AUM figures for the multi-asset hierarchy) **unchanged**.
2.  Introduce additional structure & irrelevant data so that the reasoning
    path becomes longer and therefore harder for an agent that explores
    the DB only through the exposed tools.

Schema (new):
-------------
• categories
    id            INTEGER PRIMARY KEY
    name          TEXT          -- unique, case-insensitive
    parent_id     INTEGER       -- nullable; points to categories(id)

• assets
    category_id   INTEGER       -- FK -> categories.id
    year          INTEGER       -- calendar year (e.g. 2015)
    aum_millions  REAL          -- AUM at 31-Dec of *year*

• flows  (***INTENTIONALLY IRRELEVANT for the target question***)
    flow_id       INTEGER PRIMARY KEY
    category_id   INTEGER
    date          TEXT          -- ISO date
    net_flow_mm   REAL          -- daily net flow in millions

Only `categories` and `assets` are necessary for the correct computation
but `flows` is created and populated in order to add distraction.
"""

CORE_CATEGORIES = [
    # (name, parent_name | None)
    ("multi-asset", None),
    ("asset allocation and balanced", "multi-asset"),
    ("target date/risk", "multi-asset"),
    ("fiduciary", "multi-asset"),
    ("futureadvisor", "multi-asset"),
]

# AUM values we care about (in millions, year-end 2015)
AUM_2015 = {
    "asset allocation and balanced": 185_836,
    "target date/risk": 125_664,
    "fiduciary": 64_433,
    "futureadvisor": 403,
}

# The aggregate value – NOT inserted directly; it will be derived as the sum
# of its children, hence forcing the agent to perform an extra hop.
TOTAL_MULTI_ASSET_2015 = sum(AUM_2015.values())  # 376 336


###############################################################################
# Helpers
###############################################################################

def _exec(cur, sql, *params):
    cur.execute(sql, params)


def create_schema(cur):
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id        INTEGER PRIMARY KEY,
            name      TEXT UNIQUE NOT NULL,
            parent_id INTEGER,
            FOREIGN KEY (parent_id) REFERENCES categories(id)
        );

        CREATE TABLE IF NOT EXISTS assets (
            category_id   INTEGER,
            year          INTEGER,
            aum_millions  REAL,
            PRIMARY KEY (category_id, year),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        -- Extra noisy table
        CREATE TABLE IF NOT EXISTS flows (
            flow_id     INTEGER PRIMARY KEY,
            category_id INTEGER,
            date        TEXT,
            net_flow_mm REAL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )


def insert_categories(cur):
    name_to_id = {}
    # First insert root-level categories so that children can reference them.
    for name, parent in CORE_CATEGORIES:
        if parent is None:
            _exec(cur, "INSERT OR IGNORE INTO categories(name, parent_id) VALUES(?, NULL)", name)
    cur.connection.commit()

    # Insert children.
    for name, parent in CORE_CATEGORIES:
        if parent is None:
            continue
        # fetch parent id
        cur.execute("SELECT id FROM categories WHERE name = ?", (parent,))
        parent_id = cur.fetchone()[0]
        _exec(cur, "INSERT OR IGNORE INTO categories(name, parent_id) VALUES(?, ?)", name, parent_id)

    # return dict for convenience of subsequent inserts
    cur.execute("SELECT id, name FROM categories")
    for cid, cname in cur.fetchall():
        name_to_id[cname] = cid
    return name_to_id


def insert_assets(cur, name_to_id):
    # Insert the known 2015 values for leaf categories
    for cat_name, value in AUM_2015.items():
        cat_id = name_to_id[cat_name]
        _exec(cur, "INSERT OR REPLACE INTO assets(category_id, year, aum_millions) VALUES(?, 2015, ?)", cat_id, value)

    # Insert a few irrelevant years & categories to create noise
    random.seed(42)
    for year in (2013, 2014, 2016, 2017):
        for cat_name in name_to_id.keys():
            val = random.uniform(10_000, 300_000)
            _exec(cur, "INSERT OR IGNORE INTO assets(category_id, year, aum_millions) VALUES(?, ?, ?)", name_to_id[cat_name], year, round(val, 2))

    # Also add unrelated categories (equity, fixed income) with multiple years
    unrelated = ["equity", "fixed income", "alternatives"]
    for ucat in unrelated:
        _exec(cur, "INSERT OR IGNORE INTO categories(name, parent_id) VALUES(?, NULL)", ucat)
    cur.execute("SELECT id, name FROM categories WHERE parent_id IS NULL AND name IN ('equity','fixed income','alternatives')")
    extra_roots = cur.fetchall()
    for cid, cname in extra_roots:
        for year in range(2013, 2018):
            val = random.uniform(50_000, 1_000_000)
            _exec(cur, "INSERT OR IGNORE INTO assets(category_id, year, aum_millions) VALUES(?, ?, ?)", cid, year, round(val, 2))


def insert_flows(cur, name_to_id):
    # Populate the noisy `flows` table with random daily flows for 2015
    start = datetime.date(2015, 1, 1)
    end = datetime.date(2015, 12, 31)
    delta = datetime.timedelta(days=1)
    flow_id = 1
    while start <= end:
        for cat in ("asset allocation and balanced", "target date/risk"):
            net = random.uniform(-500, 500)  # +/- $500mm daily
            _exec(cur, "INSERT INTO flows(flow_id, category_id, date, net_flow_mm) VALUES(?, ?, ?, ?)",
                  flow_id, name_to_id[cat], start.isoformat(), round(net, 2))
            flow_id += 1
        start += delta


def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_schema(cur)
    name_to_id = insert_categories(cur)
    insert_assets(cur, name_to_id)
    insert_flows(cur, name_to_id)  # noise only

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to create the SQLite database")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()