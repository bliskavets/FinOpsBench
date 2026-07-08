import argparse
import sqlite3
import random

"""
This script builds a small synthetic SQLite database that is just rich enough to
model the Space-Systems excerpt from the scenario.  Only the information that is
needed to answer the question (average operating profit for Space Systems over
2004-2006) is guaranteed to be correct – everything else is noise intended to
make the environment less trivial for an agent.

Tables
======
segments
    id          INTEGER  primary key
    name        TEXT     business segment name

operating_results
    id               INTEGER primary key
    segment_id       INTEGER  -> segments(id)
    year             INTEGER
    net_sales        INTEGER  (USD millions)
    operating_profit INTEGER  (USD millions)
    backlog          INTEGER  (USD millions)

Only three rows (2004-2006) for the Space Systems segment contain the authentic
operating-profit numbers 489, 609, and 746 (USD millions).  Additional random
rows for other segments/years are added for distraction.
"""

def build_db(output_path: str):
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    cur.execute(
        """CREATE TABLE IF NOT EXISTS segments (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )"""
    )

    cur.execute(
        """CREATE TABLE IF NOT EXISTS operating_results (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                segment_id       INTEGER NOT NULL,
                year             INTEGER NOT NULL,
                net_sales        INTEGER,
                operating_profit INTEGER,
                backlog          INTEGER,
                FOREIGN KEY(segment_id) REFERENCES segments(id)
            )"""
    )

    # ------------------------------------------------------------------
    # Deterministic core data – this is what the task relies on
    # ------------------------------------------------------------------
    # Insert Space Systems segment
    cur.execute("INSERT OR IGNORE INTO segments(name) VALUES (?)", ("Space Systems",))
    space_id = cur.execute("SELECT id FROM segments WHERE name = ?", ("Space Systems",)).fetchone()[0]

    # Operating-profit numbers from the scenario
    core_rows = [
        (space_id, 2006, 7923, 746, 18768),
        (space_id, 2005, 6820, 609, 15925),
        (space_id, 2004, 6359, 489, 16112),
    ]

    cur.executemany(
        "INSERT INTO operating_results(segment_id, year, net_sales, operating_profit, backlog)"
        " VALUES (?,?,?,?,?)",
        core_rows,
    )

    # ------------------------------------------------------------------
    # Add extra distracting data for two other segments across 2003-2007
    # so that agentic models cannot simply aggregate everything.
    # ------------------------------------------------------------------
    other_segments = ["Aeronautics", "Missiles & Fire Control"]
    for seg in other_segments:
        cur.execute("INSERT OR IGNORE INTO segments(name) VALUES (?)", (seg,))
        seg_id = cur.execute("SELECT id FROM segments WHERE name = ?", (seg,)).fetchone()[0]
        for yr in range(2003, 2008):
            # Random but reproducible values
            random.seed(hash((seg, yr)) & 0xFFFFFFFF)
            net_sales = random.randint(4000, 10000)
            operating_profit = random.randint(300, 1000)
            backlog = random.randint(10000, 25000)
            cur.execute(
                "INSERT INTO operating_results(segment_id, year, net_sales, operating_profit, backlog)"
                " VALUES (?,?,?,?,?)",
                (seg_id, yr, net_sales, operating_profit, backlog),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()
    build_db(args.output)


if __name__ == "__main__":
    main()
