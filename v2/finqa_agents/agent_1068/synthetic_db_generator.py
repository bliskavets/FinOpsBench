import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that is sufficient to answer the
# question: "Did JPMorgan Chase outperform the KBW Bank Index?".
#
# The database schema is intentionally simple at this stage – a single table
# that stores cumulative total-return values (indexed to $100 on 2010-12-31) for
# each entity and year. Later steps will replace this with a richer schema.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            year  INTEGER NOT NULL,
            cumulative_return REAL NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the five-year cumulative returns for the entities we care about."""

    data = [
        # (entity, year, cumulative_return)
        ("jpmorgan chase", 2010, 100.00),
        ("jpmorgan chase", 2011,  80.03),
        ("jpmorgan chase", 2012, 108.98),
        ("jpmorgan chase", 2013, 148.98),
        ("jpmorgan chase", 2014, 163.71),
        ("jpmorgan chase", 2015, 177.40),

        ("kbw bank index", 2010, 100.00),
        ("kbw bank index", 2011,  76.82),
        ("kbw bank index", 2012, 102.19),
        ("kbw bank index", 2013, 140.77),
        ("kbw bank index", 2014, 153.96),
        ("kbw bank index", 2015, 154.71),

        # We add the two other indices from the scenario even though they are
        # not required for the minimal solution. They will become handy when we
        # augment the environment in later steps.
        ("s&p financial index", 2010, 100.00),
        ("s&p financial index", 2011,  82.94),
        ("s&p financial index", 2012, 106.78),
        ("s&p financial index", 2013, 144.79),
        ("s&p financial index", 2014, 166.76),
        ("s&p financial index", 2015, 164.15),

        ("s&p 500 index", 2010, 100.00),
        ("s&p 500 index", 2011, 102.11),
        ("s&p 500 index", 2012, 118.44),
        ("s&p 500 index", 2013, 156.78),
        ("s&p 500 index", 2014, 178.22),
        ("s&p 500 index", 2015, 180.67),
    ]

    cur = conn.cursor()
    cur.executemany(
        """INSERT INTO cumulative_returns (entity, year, cumulative_return)
               VALUES (?, ?, ?);""",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    create_schema(conn)
    seed_data(conn)

    conn.close()
    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
