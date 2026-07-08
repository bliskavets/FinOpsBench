import argparse
import sqlite3
from pathlib import Path
import random
import itertools

"""
Augmented synthetic database generator
--------------------------------------
This *augmented* version creates a richer schema and fills it with much more
information than strictly required, on purpose, to make the agentic search
space larger and therefore harder.

Schema
======
1. segments(id INTEGER PK, name TEXT UNIQUE, parent_segment_id INTEGER NULL)
2. metrics(id INTEGER PK, name TEXT UNIQUE)
3. financial_values(
       id INTEGER PK,
       segment_id INTEGER NOT NULL,
       metric_id INTEGER NOT NULL,
       year INTEGER NOT NULL,
       value_millions REAL NOT NULL,
       currency TEXT DEFAULT 'USD',  -- just extra noise
       FOREIGN KEY (segment_id) REFERENCES segments(id),
       FOREIGN KEY (metric_id)  REFERENCES metrics(id)
   )

Although many values are random noise, we *guarantee* that the two figures
necessary to answer the task (net sales and segment income for 2005 in the
"performance and applied coatings" segment) are inserted with their exact
values (2 668 and 464 respectively).

Extra unrelated segments/metrics/years are added so that an agent can be led
astray if it does not reason properly.
"""

# ---------------------------------------------------------------------------
# Constants describing the **ground-truth** data required by the task
# ---------------------------------------------------------------------------
KEY_SEGMENT = "performance and applied coatings"
KEY_YEAR = 2005
KEY_NET_SALES = 2668.0
KEY_SEGMENT_INCOME = 464.0

# Other segments for noise
OTHER_SEGMENTS = [
    "industrial coatings",
    "optical and specialty materials",
    "commodity chemicals",
    "glass",
    "marine coatings",
    "aerospace coatings",
    "health-tech materials",
]

# Metric names – we purposefully separate the necessary ones and many extra
METRICS = [
    "net_sales",            # needed
    "segment_income",       # needed (i.e., operating income)
    "operating_margin",     # *derived* – can serve as a trap
    "assets",
    "liabilities",
    "ebitda",
    "capex",
    "headcount",
]

CURRENCIES = ["USD", "EUR", "JPY"]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS financial_values;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            parent_segment_id INTEGER,
            FOREIGN KEY (parent_segment_id) REFERENCES segments(id)
        );

        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financial_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            value_millions REAL NOT NULL,
            currency TEXT DEFAULT 'USD',
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )
    conn.commit()


def populate_segments(conn: sqlite3.Connection):
    """Insert all segments and return mapping name -> id"""
    names = [KEY_SEGMENT] + OTHER_SEGMENTS
    cur = conn.cursor()
    seg_id = {}
    for name in names:
        cur.execute("INSERT INTO segments(name) VALUES(?)", (name,))
        seg_id[name] = cur.lastrowid
    conn.commit()
    return seg_id


def populate_metrics(conn: sqlite3.Connection):
    cur = conn.cursor()
    metric_id = {}
    for name in METRICS:
        cur.execute("INSERT INTO metrics(name) VALUES(?)", (name,))
        metric_id[name] = cur.lastrowid
    conn.commit()
    return metric_id


def random_value(metric_name: str) -> float:
    """Return a plausible random value (in millions) for noise rows."""
    if metric_name == "net_sales":
        return random.uniform(500, 4000)
    if metric_name == "segment_income":
        return random.uniform(20, 800)
    if metric_name == "operating_margin":
        return random.uniform(5, 25)
    if metric_name in {"assets", "liabilities"}:
        return random.uniform(1000, 10000)
    if metric_name == "ebitda":
        return random.uniform(50, 1200)
    if metric_name == "capex":
        return random.uniform(10, 600)
    if metric_name == "headcount":
        return random.uniform(0.5, 50)  # thousand people assumed
    # default fallback
    return random.uniform(1, 100)


def populate_financial_values(conn: sqlite3.Connection, seg_id_map, metric_id_map):
    cur = conn.cursor()

    # --- Insert the *crucial* rows first (ground-truth) ---------------------
    cur.execute(
        """INSERT INTO financial_values(segment_id, metric_id, year, value_millions, currency)
             VALUES (?, ?, ?, ?, ?)""",
        (seg_id_map[KEY_SEGMENT], metric_id_map["net_sales"], KEY_YEAR, KEY_NET_SALES, "USD"),
    )
    cur.execute(
        """INSERT INTO financial_values(segment_id, metric_id, year, value_millions, currency)
             VALUES (?, ?, ?, ?, ?)""",
        (seg_id_map[KEY_SEGMENT], metric_id_map["segment_income"], KEY_YEAR, KEY_SEGMENT_INCOME, "USD"),
    )

    # --- Add a *misleading* derived metric row (operating_margin) ----------
    cur.execute(
        """INSERT INTO financial_values(segment_id, metric_id, year, value_millions, currency)
             VALUES (?, ?, ?, ?, ?)""",
        (
            seg_id_map[KEY_SEGMENT],
            metric_id_map["operating_margin"],
            KEY_YEAR,
            round(KEY_SEGMENT_INCOME / KEY_NET_SALES * 100, 2),
            "USD",
        ),
    )

    # --- Generate a lot of *noise* data for other segments / years / metrics
    all_segments = list(seg_id_map.keys())
    all_metrics = list(metric_id_map.keys())

    years = list(range(2003, 2009))

    for segment, metric_name, year in itertools.product(all_segments, all_metrics, years):
        # Skip if we already inserted the ground-truth rows above
        if (
            segment == KEY_SEGMENT
            and year == KEY_YEAR
            and metric_name in {"net_sales", "segment_income", "operating_margin"}
        ):
            continue
        # 70% chance of creating a row → some holes in the data
        if random.random() < 0.7:
            value = random_value(metric_name)
            curr = random.choice(CURRENCIES)
            cur.execute(
                "INSERT INTO financial_values(segment_id, metric_id, year, value_millions, currency)"
                " VALUES (?, ?, ?, ?, ?)",
                (seg_id_map[segment], metric_id_map[metric_name], year, value, curr),
            )

    conn.commit()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database file that will be generated.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    if db_path.exists():
        db_path.unlink()  # start fresh

    with sqlite3.connect(str(db_path)) as conn:
        create_schema(conn)
        seg_map = populate_segments(conn)
        metric_map = populate_metrics(conn)
        populate_financial_values(conn, seg_map, metric_map)

    print(f"Augmented synthetic finance DB created at {db_path}")


if __name__ == "__main__":
    main()