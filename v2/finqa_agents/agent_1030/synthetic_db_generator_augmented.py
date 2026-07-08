import argparse
import sqlite3
import random
from pathlib import Path

# We build a more elaborate synthetic finance database containing several lease
# arrangements.  Only one of them – the “Grand Gulf sale and leaseback” – holds
# the data that are relevant to the question.  The presence of the additional
# leases and tables makes the environment noisier and therefore harder for an
# agent to navigate.

# ----------------------------  Data definition  --------------------------------

def _base_data():
    """Return the core data for the augmented DB in a deterministic way."""
    # Keep the RNG deterministic so that the database is reproducible.
    rng = random.Random(42)

    leases = [
        # (lease_id, lease_name, implicit_rate)
        (1, "Grand Gulf sale and leaseback", 5.13),
        (2, "River Bend sale and leaseback", 4.75),
        (3, "Transmission tower master lease", 6.00),
    ]

    # Payment schedules ─ list of tuples (lease_id, payment_year_label, amount_thousands)
    # ----------------------------------------------------------------------------------
    schedule = []

    # Lease 1 – the real one from the scenario
    gg_rows = [
        ("2018", 17188),
        ("2019", 17188),
        ("2020", 17188),
        ("2021", 17188),
        ("2022", 17188),
        ("years thereafter", 240625),
    ]
    total_gg = sum(v for _, v in gg_rows)
    schedule.extend([(1, year, amt) for year, amt in gg_rows])
    schedule.append((1, "total", total_gg))

    # Add an interest row for completeness (not part of schedule but persisted in
    # a dedicated table below)
    interest_rows = [(1, 292209)]

    # -------------------------------------------------------------------------
    # Fabricate two additional, irrelevant leases with noisy data
    # -------------------------------------------------------------------------
    for lease_id in (2, 3):
        # generate five yearly payments and an aggregated “years thereafter”
        year_rows = []
        current_year = 2018
        for _ in range(5):
            payment = rng.randint(14000, 26000)
            year_rows.append((str(current_year), payment))
            current_year += 1
        years_after = rng.randint(180000, 350000)
        year_rows.append(("years thereafter", years_after))
        total = sum(v for _, v in year_rows)
        schedule.extend([(lease_id, y, a) for y, a in year_rows])
        schedule.append((lease_id, "total", total))
        # random interest figure
        interest_rows.append((lease_id, rng.randint(200000, 400000)))

    return leases, schedule, interest_rows


# ----------------------------  DDL helpers  ------------------------------------

DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS leases (
        lease_id       INTEGER PRIMARY KEY,
        lease_name     TEXT UNIQUE NOT NULL,
        implicit_rate  REAL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS lease_payment_schedule (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        lease_id            INTEGER NOT NULL,
        payment_year_label  TEXT NOT NULL,
        amount_thousands    INTEGER NOT NULL,
        FOREIGN KEY (lease_id) REFERENCES leases(lease_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS lease_interest (
        lease_id                   INTEGER PRIMARY KEY,
        interest_amount_thousands  INTEGER NOT NULL,
        FOREIGN KEY (lease_id) REFERENCES leases(lease_id)
    );
    """,
]


def create_augmented_db(db_path: Path):
    """Create the augmented SQLite database with additional noise tables."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Execute DDL
    for ddl in DDL_STATEMENTS:
        cur.execute(ddl)

    # Clear existing data (idempotency)
    cur.executescript(
        """
        DELETE FROM lease_interest;
        DELETE FROM lease_payment_schedule;
        DELETE FROM leases;
        """
    )

    leases, schedule, interest_rows = _base_data()

    # Insert data
    cur.executemany(
        "INSERT INTO leases (lease_id, lease_name, implicit_rate) VALUES (?, ?, ?);",
        leases,
    )
    cur.executemany(
        "INSERT INTO lease_payment_schedule (lease_id, payment_year_label, amount_thousands) VALUES (?, ?, ?);",
        schedule,
    )
    cur.executemany(
        "INSERT INTO lease_interest (lease_id, interest_amount_thousands) VALUES (?, ?);",
        interest_rows,
    )

    conn.commit()
    conn.close()


# ----------------------------  CLI entrypoint  --------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_augmented_db(db_path)


if __name__ == "__main__":
    main()