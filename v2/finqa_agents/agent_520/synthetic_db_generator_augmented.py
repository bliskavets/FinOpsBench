import argparse
import os
import random
import sqlite3
from datetime import date


###############################################################################
# Synthetic (Augmented) Finance DB Generator                                 #
###############################################################################
# The goal of this augmented database is to introduce a more realistic,      #
# multi-table schema with additional (irrelevant) data so that an LLM agent   #
# has to navigate a slightly more complex environment.                        #
#                                                                             #
# Schema overview                                                             #
# --------------------------------------------------------------------------- #
# 1. reports            – one row per reporting date                          #
# 2. categories         – master list of option award categories              #
# 3. option_metrics     – core numeric data per (report, category) pair       #
# 4. option_events      – noisy distraction table with historical events      #
#                                                                             #
# The answer to the benchmark question is still encoded in option_metrics for #
# report_date = 2015-12-26 and categories "vested" & "total".                #
###############################################################################

def create_augmented_database(db_path: str):
    # ---------------------------------------------------------------------
    # If a DB already exists at the target path, delete it to start fresh.
    # ---------------------------------------------------------------------
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK support just to be tidy.
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------------------------------------------------------------
    # Table definitions
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE reports (
            report_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT    NOT NULL UNIQUE               -- ISO date string
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE option_metrics (
            metric_id                        INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id                        INTEGER NOT NULL,
            category_id                      INTEGER NOT NULL,
            num_options_millions             REAL    NOT NULL,
            weighted_avg_exercise_price      REAL,
            weighted_avg_remaining_years     REAL,
            aggregate_intrinsic_millions     REAL,
            FOREIGN KEY (report_id)   REFERENCES reports(report_id),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )

    # Distraction table: events such as grants / cancellations etc.
    cur.execute(
        """
        CREATE TABLE option_events (
            event_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date     TEXT NOT NULL,
            employee_id    INTEGER,
            event_type     TEXT,               -- grant / exercise / cancel / forfeit
            num_options    INTEGER,
            exercise_price REAL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate master data (reports & categories)
    # ------------------------------------------------------------------
    report_dates = [
        "2013-12-28",
        "2014-12-27",
        "2015-12-26",  # <-- the key date for the benchmark answer
        "2016-12-31",
    ]
    cur.executemany("INSERT INTO reports (report_date) VALUES (?);", [(d,) for d in report_dates])

    categories = [
        "vested",
        "expected_to_vest",
        "total",
        "cancelled",          # noise
        "exercised"           # noise
    ]
    cur.executemany("INSERT INTO categories (name) VALUES (?);", [(c,) for c in categories])

    # Helper maps to FK IDs
    cur.execute("SELECT report_id, report_date FROM reports;")
    report_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT category_id, name FROM categories;")
    category_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate option_metrics – seed realistic data & plenty of noise
    # ------------------------------------------------------------------
    def seed_metrics(report, cat, num, price, years, intrinsic):
        cur.execute(
            """
            INSERT INTO option_metrics (
                report_id,
                category_id,
                num_options_millions,
                weighted_avg_exercise_price,
                weighted_avg_remaining_years,
                aggregate_intrinsic_millions
            ) VALUES (?, ?, ?, ?, ?, ?);""",
            (
                report_id_map[report],
                category_id_map[cat],
                num,
                price,
                years,
                intrinsic,
            ),
        )

    # **** 2015-12-26 – data required for the answer ****
    seed_metrics("2015-12-26", "vested",            43.8, 21.07, 1.8, 609)
    seed_metrics("2015-12-26", "expected_to_vest",   9.6,  24.07, 4.1, 104)
    seed_metrics("2015-12-26", "total",             53.4, 21.61, 2.2, 713)

    # Additional noisy categories for 2015
    seed_metrics("2015-12-26", "cancelled", 1.2, 25.50, 0.0, 0)
    seed_metrics("2015-12-26", "exercised", 5.0, 18.00, 0.0, 90)

    # **** Other years – arbitrary synthetic numbers (noise) ****
    rnd = random.Random(42)  # deterministic for reproducibility

    for report in [d for d in report_dates if d != "2015-12-26"]:
        # Generate plausible but irrelevant metrics for every category
        for cat in categories:
            # Simple random generation logic; ensure that 'total' roughly sums
            if cat == "vested":
                num = round(rnd.uniform(30, 50), 1)
            elif cat == "expected_to_vest":
                num = round(rnd.uniform(5, 15), 1)
            elif cat == "total":
                # force total = vested + expected_to_vest
                # first fetch what we inserted earlier for this report (if any)
                cur.execute(
                    """
                    SELECT SUM(num_options_millions)
                    FROM option_metrics m
                    JOIN categories c  ON m.category_id = c.category_id
                    JOIN reports   r  ON m.report_id    = r.report_id
                    WHERE r.report_date = ? AND c.name IN ('vested','expected_to_vest');
                    """,
                    (report,),
                )
                subtotal = cur.fetchone()[0] or 0
                num = round(subtotal, 1)
            else:
                num = round(rnd.uniform(0, 3), 1)

            price = round(rnd.uniform(15, 30), 2)
            years = round(rnd.uniform(0.5, 5), 1)
            intrinsic = round(num * rnd.uniform(10, 20), 0)
            seed_metrics(report, cat, num, price, years, intrinsic)

    # ------------------------------------------------------------------
    # Populate distraction option_events table
    # ------------------------------------------------------------------
    for i in range(500):
        evt_date = date(2013 + rnd.randint(0, 3), rnd.randint(1, 12), rnd.randint(1, 28)).isoformat()
        employee_id = rnd.randint(10000, 20000)
        evt_type = rnd.choice(["grant", "exercise", "cancel", "forfeit"])
        num_opts = rnd.randint(100, 5000)
        exercise_price = round(rnd.uniform(10, 35), 2)
        cur.execute(
            """
            INSERT INTO option_events (event_date, employee_id, event_type, num_options, exercise_price)
            VALUES (?, ?, ?, ?, ?);
            """,
            (evt_date, employee_id, evt_type, num_opts, exercise_price),
        )

    conn.commit()
    conn.close()


###############################################################################
# Entry-point (CLI)                                                           #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the benchmark task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
