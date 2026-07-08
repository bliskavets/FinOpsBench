import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds an *augmented* SQLite database for the Dish Network
capital-lease scenario.  The schema is intentionally richer than the minimal
one used in the baseline solution so that answering the target question now
requires navigating multiple tables and ignoring irrelevant noise records.

Schema
------
1. satellites
   id        INTEGER  PRIMARY KEY
   name      TEXT     Satellite name (e.g., "Anik F3")
   operator  TEXT     The company that leases/operates the satellite
                      (e.g., "Dish Network Corporation", "OtherCorp")

2. lease_payment_schedules
   satellite_id  INTEGER  FK -> satellites.id
   year_bucket   TEXT     A label such as "2019", "thereafter", etc.
   payment_kind  TEXT     Either "minimum" (future minimum lease payment),
                          "interest", etc.  Only "minimum" is relevant for
                          the final answer, but extra kinds are added to
                          increase complexity.
   amount        REAL     Dollar amount in thousands.
   PRIMARY KEY (satellite_id, year_bucket, payment_kind)

3. lease_payment_totals
   category  TEXT   PRIMARY KEY   (e.g., "total minimum lease payments")
   amount    REAL   Aggregate amount across *Dish Network* satellites only.
                   Having this table means one can obtain the grand total in
                   a single hop, but agents might instead try to derive it by
                   summing the granular schedule rows.

The database purposefully includes an extra satellite operated by "OtherCorp"
with its own lease schedule to act as a decoy.  Tools written later will have
to filter by operator to avoid including these noise payments.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite database (overwriting if it already exists)."""
    # Ensure the parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    # If the file exists from an earlier run, wipe it so we always start fresh
    if Path(db_path).exists():
        Path(db_path).unlink()

    return sqlite3.connect(db_path)


def build_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE satellites (
            id        INTEGER PRIMARY KEY,
            name      TEXT NOT NULL,
            operator  TEXT NOT NULL
        );

        CREATE TABLE lease_payment_schedules (
            satellite_id  INTEGER NOT NULL,
            year_bucket   TEXT NOT NULL,
            payment_kind  TEXT NOT NULL,
            amount        REAL NOT NULL,
            PRIMARY KEY (satellite_id, year_bucket, payment_kind),
            FOREIGN KEY (satellite_id) REFERENCES satellites(id)
        );

        CREATE TABLE lease_payment_totals (
            category TEXT PRIMARY KEY,
            amount   REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Insert satellites (two Dish-operated + one decoy)
    # ------------------------------------------------------------------
    satellites = [
        (1, "Anik F3", "Dish Network Corporation"),
        (2, "Ciel II", "Dish Network Corporation"),
        (3, "EchoStar XX", "OtherCorp"),  # decoy / noise satellite
    ]
    cur.executemany("INSERT INTO satellites (id, name, operator) VALUES (?, ?, ?)", satellites)

    # ------------------------------------------------------------------
    # 2. Insert granular lease payment schedules for *minimum* payments
    #    (Amounts below are in thousands and are carefully chosen so that
    #    the Dish-only totals match the disclosure in the source document.)
    # ------------------------------------------------------------------
    dish_schedule_rows = []
    # Bucket totals as reported (in thousands)
    bucket_totals = {
        "2015": 77089,
        "2016": 76809,
        "2017": 76007,
        "2018": 75982,
        "2019": 50331,
        "thereafter": 112000,
    }

    # Split each bucket between Anik F3 (id=1) and Ciel II (id=2)
    for year, total_amt in bucket_totals.items():
        # Simple deterministic split: roughly half to each, differing by ±1
        half = total_amt // 2
        first = half
        second = total_amt - half  # ensures exact total
        dish_schedule_rows.extend([
            (1, year, "minimum", float(first)),
            (2, year, "minimum", float(second)),
        ])

    # Noise satellite gets its own unrelated minimum schedule (decoy)
    noise_schedule_rows = [
        # (satellite_id, year_bucket, payment_kind, amount)
        (3, "2015", "minimum", 30000.0),
        (3, "2016", "minimum", 30000.0),
        (3, "2017", "minimum", 30000.0),
        (3, "2018", "minimum", 30000.0),
        (3, "2019", "minimum", 30000.0),
        (3, "thereafter", "minimum", 100000.0),
    ]

    # Add some completely irrelevant interest rows to all satellites
    interest_rows = [
        (1, "2019", "interest", 5000.0),
        (2, "2019", "interest", 4800.0),
        (3, "2019", "interest", 9000.0),
    ]

    cur.executemany(
        """
        INSERT INTO lease_payment_schedules (satellite_id, year_bucket, payment_kind, amount)
        VALUES (?, ?, ?, ?)""",
        dish_schedule_rows + noise_schedule_rows + interest_rows,
    )

    # ------------------------------------------------------------------
    # 3. Insert aggregate totals for Dish Network satellites only
    # ------------------------------------------------------------------
    total_minimum = sum(bucket_totals.values())  # 468,218 (already in thousands)
    cur.execute(
        "INSERT INTO lease_payment_totals (category, amount) VALUES (?, ?)",
        ("total minimum lease payments", float(total_minimum)),
    )

    # Additional decoy total (interest)
    cur.execute(
        "INSERT INTO lease_payment_totals (category, amount) VALUES (?, ?)",
        ("total interest expense", 35000.0),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser("Generate augmented synthetic finance DB for Dish Network lease payments scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        populate_data(conn)
        print(f"Augmented database written to {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
