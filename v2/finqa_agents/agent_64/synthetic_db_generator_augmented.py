import argparse
import random
import sqlite3
from datetime import date, timedelta

# ---------------------------------------------------------------------------
# Helper-level utilities
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Return a connection to the SQLite database located at *db_path*."""
    return sqlite3.connect(db_path)


def create_tables(conn: sqlite3.Connection) -> None:
    """Install a richer schema than the minimal one used in the simple setting."""

    cur = conn.cursor()

    # Master list of entities (companies / indices / anything else)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS entities (
            entity_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT NOT NULL           -- e.g. "company", "index"
        );
        """
    )

    # Calendar table ‑- completely superfluous for the answer but nice noise
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS calendar (
            cal_date       TEXT PRIMARY KEY,           -- YYYY-MM-DD
            fiscal_year    INTEGER NOT NULL,
            fiscal_qtr     INTEGER NOT NULL CHECK (fiscal_qtr BETWEEN 1 AND 4)
        );
        """
    )

    # Cumulative total-return values linked to entities by FK
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS performance (
            perf_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id      INTEGER NOT NULL,
            cal_date       TEXT NOT NULL,
            cumulative_val REAL  NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(entity_id)
        );
        """
    )

    # (Irrelevant) membership information – adds another potential trap
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS index_membership (
            idx_mem_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            index_id     INTEGER NOT NULL,
            member_id    INTEGER NOT NULL,
            start_date   TEXT NOT NULL,
            end_date     TEXT,
            FOREIGN KEY (index_id)  REFERENCES entities(entity_id),
            FOREIGN KEY (member_id) REFERENCES entities(entity_id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _insert_entities(cur: sqlite3.Cursor):
    """Insert companies and indices – real ones plus a handful of red herrings."""

    entities = [
        ("apple inc.", "company"),
        ("s&p 500 index", "index"),
        ("s&p computer hardware index", "index"),
        ("dow jones us technology supersector index", "index"),
        # A few entities that are completely irrelevant to the answer
        ("orange devices corp.", "company"),
        ("nasdaq composite index", "index"),
        ("global gadget holdings", "company"),
    ]

    cur.executemany("INSERT OR IGNORE INTO entities(name, category) VALUES(?, ?);", entities)


def _generate_calendar(cur: sqlite3.Cursor, start_year: int = 2007, end_year: int = 2015):
    """Populate *calendar* with September-30 year-ends for *start_year* … *end_year*."""

    calendar_rows = []
    for yr in range(start_year, end_year + 1):
        cal_date = f"{yr}-09-30"
        calendar_rows.append((cal_date, yr, 4))  # treat Sep-30 as fiscal Q4 for noise

    cur.executemany("INSERT OR IGNORE INTO calendar(cal_date, fiscal_year, fiscal_qtr) VALUES(?, ?, ?);", calendar_rows)


def _insert_performance(cur: sqlite3.Cursor):
    """Insert cumulative return numbers.

    Real values for 2008-2013 for four entities are preserved.  All other
    combinations receive pseudo-random but plausible values (not relevant to
    the task)."""

    # Map entity name → id for convenience
    cur.execute("SELECT entity_id, name FROM entities;")
    id_map = {name: eid for (eid, name) in cur.fetchall()}

    # Canonical dates needed for the answer
    canon_dates = [
        "2008-09-30",
        "2009-09-30",
        "2010-09-30",
        "2011-09-30",
        "2012-09-30",
        "2013-09-30",
    ]

    # True numbers from the disclosure
    real_values = {
        "apple inc.":                     [100, 163, 250, 335, 589, 431],
        "s&p 500 index":                  [100,  93, 103, 104, 135, 161],
        "s&p computer hardware index":    [100, 118, 140, 159, 255, 197],
        "dow jones us technology supersector index": [100, 111, 124, 128, 166, 175],
    }

    # Insert authentic rows first
    authentic_rows = []
    for ent_name, values in real_values.items():
        eid = id_map[ent_name]
        for d, val in zip(canon_dates, values):
            authentic_rows.append((eid, d, float(val)))

    cur.executemany(
        "INSERT INTO performance(entity_id, cal_date, cumulative_val) VALUES(?, ?, ?);",
        authentic_rows,
    )

    # Now create noise: more dates (2007 & 2014-15) *and* values for the fake entities
    # plus extra random dates for the existing entities.
    noise_entities = list(id_map.values())

    # Build a broader set of dates (all Sep-30 year-ends 2007-2015)
    all_dates = [f"{yr}-09-30" for yr in range(2007, 2016)]

    noise_rows = []
    rng = random.Random(42)
    for eid in noise_entities:
        for d in all_dates:
            # Skip rows that already exist (for authentic data)
            if (eid, d) in {(row[0], row[1]) for row in authentic_rows}:
                continue
            base = rng.randint(40, 300)  # completely arbitrary but plausible values
            noise_rows.append((eid, d, float(base)))

    cur.executemany(
        "INSERT INTO performance(entity_id, cal_date, cumulative_val) VALUES(?, ?, ?);",
        noise_rows,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main(output_path: str):
    # Create the DB & populate schema / data
    conn = create_connection(output_path)
    create_tables(conn)
    cur = conn.cursor()

    _insert_entities(cur)
    _generate_calendar(cur)
    _insert_performance(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance database with distractors."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    main(args.output)