import argparse
import random
import sqlite3
from pathlib import Path


SEGMENTS = [
    "Investment Management",
    "Investment Banking",
    "Global Markets",
    "Corporate Services",
]

YEARS = [2010, 2011, 2012, 2013]

METRICS = [
    "transaction_revenues",
    "total_net_revenues",
    "management_and_other_fees",
    "incentive_fees",
    "operating_expenses",
    "pre_tax_earnings",
]

# Key numbers we must preserve for the question
IM_2012_TRANSACTION_REVENUES = 416
IM_2012_TOTAL_NET_REVENUES = 5222


def _random_value(metric: str) -> float:
    """Generate a semi-realistic random value for a given metric (in millions).
    The ranges are chosen so that distractor values look plausible but remain
    arbitrary.  We are *not* trying to replicate real data here – just to
    populate the DB with additional rows to increase search space size.
    """
    if metric == "transaction_revenues":
        return random.randint(300, 1500)
    elif metric == "total_net_revenues":
        return random.randint(2000, 12000)
    elif metric == "management_and_other_fees":
        return random.randint(3000, 7000)
    elif metric == "incentive_fees":
        return random.randint(100, 1500)
    elif metric == "operating_expenses":
        return random.randint(2000, 9000)
    elif metric == "pre_tax_earnings":
        return random.randint(-500, 4000)
    else:
        # generic fallback
        return random.randint(100, 5000)


def create_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition.
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financial_values (
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (segment_id, year, metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(id) ON DELETE CASCADE,
            FOREIGN KEY (metric_id) REFERENCES metrics(id) ON DELETE CASCADE
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables.
    # ------------------------------------------------------------------
    cur.executemany("INSERT OR IGNORE INTO segments(name) VALUES (?)", [(s,) for s in SEGMENTS])
    cur.executemany("INSERT OR IGNORE INTO metrics(name) VALUES (?)", [(m,) for m in METRICS])

    # Helper dicts for ids
    cur.execute("SELECT id, name FROM segments")
    segment_name_to_id = {name: seg_id for seg_id, name in cur.fetchall()}

    cur.execute("SELECT id, name FROM metrics")
    metric_name_to_id = {name: m_id for m_id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate fact table with random data + the canonical values we need.
    # ------------------------------------------------------------------
    rows = []
    for segment in SEGMENTS:
        for year in YEARS:
            for metric in METRICS:
                # Canonical override for the key numbers we care about.
                if (
                    segment == "Investment Management"
                    and year == 2012
                    and metric == "transaction_revenues"
                ):
                    value = IM_2012_TRANSACTION_REVENUES
                elif (
                    segment == "Investment Management"
                    and year == 2012
                    and metric == "total_net_revenues"
                ):
                    value = IM_2012_TOTAL_NET_REVENUES
                else:
                    # generate synthetic noise
                    value = _random_value(metric)

                rows.append(
                    (
                        segment_name_to_id[segment],
                        year,
                        metric_name_to_id[metric],
                        float(value),
                    )
                )

    cur.executemany(
        """
        INSERT OR REPLACE INTO financial_values
            (segment_id, year, metric_id, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()