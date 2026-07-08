import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator introduces a more elaborate
schema as well as significantly more data than the minimal version that was
sufficient to compute the Ingalls share of backlog.

Key design choices that add indirection / complexity for an agent:

1.  Backlog figures are **split by category** (funded vs. unfunded) and stored
    _one row per component_ rather than the simple wide table of the minimal
    DB.  Re-assembling the total backlog therefore requires grouping &
    aggregation.

2.  A dedicated `segments` dimension table is introduced and every fact table
    references it via a foreign-key.  This forces an additional join step.

3.  Extraneous segments ("Mission Systems", "Space Systems", …) and extra years
    (2016, 2018) are inserted to create distraction.  The 2017 numbers still
    reconcile to the narrative so that the correct answer (37.4%) remains
    obtainable.

4.  Additional noisy tables (`contract_awards`, `employee_counts`) are created
    even though they are irrelevant for the specific question.  Poorly designed
    agents may waste tool calls exploring them.

Despite the extra complexity, the database is *self-consistent*:
   •  Totals for 2017 and 2018 exactly equal the sum of their constituent
      segments.
   •  The data for 2017 match the original narrative table used to derive the
      ground-truth answer.
"""

# ---------------------------------------------------------------------------
#                                CONSTANT DATA
# ---------------------------------------------------------------------------
SEGMENTS = [
    "Ingalls",
    "Newport News",
    "Technical Solutions",
    "Mission Systems",   # noise — zero backlog for 2017 to keep totals intact
    "Space Systems"      # noise — zero backlog for 2017 to keep totals intact
]

# backlog_data[(segment, year)] = {"funded": x, "unfunded": y}
backlog_data = {
    # -------------------- 2016 (COMPLETELY IRRELEVANT) ---------------------
    ("Ingalls",             2016): {"funded": 5_800,  "unfunded": 2_300},
    ("Newport News",        2016): {"funded": 6_900,  "unfunded": 5_400},
    ("Technical Solutions", 2016): {"funded":   450,  "unfunded":   300},

    # Two noisy segments with random numbers that **do not exist** in 2017 but
    # appear in other years to mislead an agent.
    ("Mission Systems",     2016): {"funded": 1_200,  "unfunded":   800},
    ("Space Systems",       2016): {"funded":   600,  "unfunded":   400},

    # --------------------------- 2017 (IMPORTANT) --------------------------
    ("Ingalls",             2017): {"funded": 5_920,  "unfunded": 2_071},
    ("Newport News",        2017): {"funded": 6_976,  "unfunded": 5_608},
    ("Technical Solutions", 2017): {"funded":   478,  "unfunded":   314},
    # Keep the noisy segments at *zero* so company-wide totals are unchanged.
    ("Mission Systems",     2017): {"funded":     0,  "unfunded":     0},
    ("Space Systems",       2017): {"funded":     0,  "unfunded":     0},

    # --------------------------- 2018 (DISTRACTION) ------------------------
    ("Ingalls",             2018): {"funded": 9_943,  "unfunded": 1_422},
    ("Newport News",        2018): {"funded": 6_767,  "unfunded": 4_144},
    ("Technical Solutions", 2018): {"funded":   339,  "unfunded":   380},
    # Noisy segments now have *non-zero* values again
    ("Mission Systems",     2018): {"funded": 2_300,  "unfunded": 1_500},
    ("Space Systems",       2018): {"funded":   750,  "unfunded":   450},
}

# Some random contract awards (irrelevant but adds clutter) — values in million $
contract_awards = [
    ("Ingalls",             2017, 3_100),
    ("Newport News",        2017, 2_700),
    ("Technical Solutions", 2017,   450),
    ("Mission Systems",     2017,   200),
    ("Space Systems",       2017,   120),
]

# Random employee head-counts (noise)
employee_counts = [
    ("Ingalls",             2017, 11_200),
    ("Newport News",        2017, 23_500),
    ("Technical Solutions", 2017,  4_000),
    ("Mission Systems",     2017,  7_800),
    ("Space Systems",       2017,  2_100),
]

# ---------------------------------------------------------------------------
#                               DB CREATION LOGIC
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );

        -- One row per (segment, year, category)
        CREATE TABLE IF NOT EXISTS backlog_components (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER REFERENCES segments(id),
            year       INTEGER,
            category   TEXT CHECK(category IN ('funded','unfunded')),
            amount     REAL,
            UNIQUE(segment_id, year, category)
        );

        /*  Aggregated company-wide totals for convenience.  These are NOT
            strictly required to answer the question but could be useful for
            alternative solution paths. */
        CREATE TABLE IF NOT EXISTS backlog_totals (
            year         INTEGER,
            category     TEXT CHECK(category IN ('funded','unfunded')),
            amount       REAL,
            PRIMARY KEY (year, category)
        );

        /* Additional noisy tables */
        CREATE TABLE IF NOT EXISTS contract_awards (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER REFERENCES segments(id),
            year       INTEGER,
            value      REAL
        );

        CREATE TABLE IF NOT EXISTS employee_counts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER REFERENCES segments(id),
            year       INTEGER,
            headcount  INTEGER
        );
        """
    )


def populate_segments(cur: sqlite3.Cursor) -> dict:
    """Insert segments and return mapping name -> segment_id"""
    cur.executemany(
        "INSERT OR IGNORE INTO segments(name) VALUES (?);",
        [(name,) for name in SEGMENTS],
    )
    cur.execute("SELECT id, name FROM segments;")
    return {name: sid for sid, name in cur.fetchall()}


def populate_backlog(cur: sqlite3.Cursor, seg_map):
    component_rows = []
    for (seg_name, year), vals in backlog_data.items():
        sid = seg_map[seg_name]
        component_rows.append((sid, year, "funded",   float(vals["funded"])) )
        component_rows.append((sid, year, "unfunded", float(vals["unfunded"])) )
    cur.executemany(
        """
        INSERT OR IGNORE INTO backlog_components
              (segment_id, year, category, amount)
        VALUES (?, ?, ?, ?);
        """,
        component_rows,
    )

    # ------------------------------------------------------------------
    # Derive company-wide totals for each year and category and store them
    # in backlog_totals for the agent to (optionally) query.
    # ------------------------------------------------------------------
    cur.execute(
        """
        INSERT OR REPLACE INTO backlog_totals (year, category, amount)
        SELECT year, category, SUM(amount)
        FROM   backlog_components bc
        JOIN   segments s ON s.id = bc.segment_id
        WHERE  s.name != 'total'       -- ignore hypothetical total row
        GROUP  BY year, category;
        """
    )


def populate_noise_tables(cur: sqlite3.Cursor, seg_map):
    # Contract awards
    cur.executemany(
        """
        INSERT OR IGNORE INTO contract_awards (segment_id, year, value)
        VALUES (?, ?, ?);
        """,
        [(seg_map[name], yr, val) for name, yr, val in contract_awards],
    )

    # Employee counts
    cur.executemany(
        """
        INSERT OR IGNORE INTO employee_counts (segment_id, year, headcount)
        VALUES (?, ?, ?);
        """,
        [(seg_map[name], yr, hc) for name, yr, hc in employee_counts],
    )


# ---------------------------------------------------------------------------
#                                   MAIN
# ---------------------------------------------------------------------------

def create_db(path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_schema(cur)
    seg_map = populate_segments(cur)
    populate_backlog(cur, seg_map)
    populate_noise_tables(cur, seg_map)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the augmented SQLite DB should be written",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
