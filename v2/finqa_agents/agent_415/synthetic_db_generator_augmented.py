import argparse
import os
import sqlite3


def create_augmented_database(db_path: str):
    """Create a richer, more distracting finance database yet still keep the
    information required to compute outstanding shares for Hologic, Inc.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core reference tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE company (
            id      INTEGER PRIMARY KEY,
            name    TEXT NOT NULL,
            ticker  TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE unit (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            multiplier  REAL NOT NULL   -- multiply stored value by this to get absolute dollars
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metric (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            category    TEXT NOT NULL    -- e.g. money, per_share
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_data (
            company_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL    NOT NULL,
            unit_id     INTEGER NOT NULL,
            PRIMARY KEY (company_id, year, metric_id),
            FOREIGN KEY (company_id) REFERENCES company(id),
            FOREIGN KEY (metric_id)  REFERENCES metric(id),
            FOREIGN KEY (unit_id)    REFERENCES unit(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate reference data
    # ------------------------------------------------------------------
    companies = [
        (1, "Hologic, Inc.", "HOLX"),
        (2, "Cytyc Corporation", "CYTC"),
        (3, "FooTech Holdings", "FTH"),
        (4, "BarMed, Inc.", "BARM"),
    ]
    cur.executemany("INSERT INTO company VALUES (?, ?, ?)", companies)

    units = [
        (1, "thousand_usd", 1000.0),
        (2, "usd", 1.0),
        (3, "usd_per_share", 1.0),
    ]
    cur.executemany("INSERT INTO unit VALUES (?, ?, ?)", units)

    metrics = [
        (1, "net_income", "money"),
        (2, "net_revenue", "money"),
        (3, "eps_basic", "per_share"),
        (4, "eps_diluted", "per_share"),
    ]
    cur.executemany("INSERT INTO metric VALUES (?, ?, ?)", metrics)

    # ------------------------------------------------------------------
    # Populate fact table – real values + plenty of distractors
    # ------------------------------------------------------------------
    fd_rows = []

    # --- Hologic data (needed for the task) ---------------------------
    fd_rows.extend(
        [
            (1, 2007, 1, 62600.0, 1),  # net_income in thousand_usd
            (1, 2007, 3, 0.52, 3),     # eps_basic in usd_per_share
            (1, 2007, 4, 0.50, 3),     # eps_diluted
            (1, 2007, 2, 1472400.0, 1),  # net_revenue – not strictly required
        ]
    )

    # Additional years for Hologic (noise)
    fd_rows.extend(
        [
            (1, 2006, 1, 55000.0, 1),
            (1, 2006, 3, 0.48, 3),
            (1, 2008, 1, 71500.0, 1),
            (1, 2008, 3, 0.55, 3),
        ]
    )

    # --- Other companies (pure distraction) ---------------------------
    import random
    random.seed(42)

    for comp_id in [2, 3, 4]:
        for yr in [2006, 2007, 2008]:
            net_inc = random.randint(20000, 90000)
            eps_b = round(random.uniform(0.2, 1.5), 2)
            fd_rows.append((comp_id, yr, 1, float(net_inc), 1))  # net_income
            fd_rows.append((comp_id, yr, 3, eps_b, 3))           # eps_basic

    cur.executemany(
        "INSERT INTO financial_data (company_id, year, metric_id, value, unit_id) VALUES (?, ?, ?, ?, ?)",
        fd_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the generated SQLite database",
    )
    args = parser.parse_args()

    if os.path.exists(args.output):
        os.remove(args.output)

    create_augmented_database(args.output)
