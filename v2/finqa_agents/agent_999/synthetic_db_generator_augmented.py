import argparse
import os
import random
import sqlite3


def create_database(db_path: str):
    """Create a more complex synthetic finance database that still contains
    all information required to answer the equity-compensation question, but
    with extra structure and distracting data so that the path to the answer
    involves several hops.
    """
    # Always start from a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema design
    # ------------------------------------------------------------------
    cur.executescript(
        """
        /* Core table describing each equity compensation plan. */
        CREATE TABLE plans (
            plan_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name    TEXT NOT NULL,
            approved_by_security_holders INTEGER NOT NULL,  -- 1 = yes, 0 = no
            inception_year INTEGER,
            issuer       TEXT
        );

        /* Metric values (outstanding / remaining) are stored one-per-row, per plan & year. */
        CREATE TABLE plan_metrics (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id      INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            metric_type  TEXT NOT NULL,                  -- e.g. "outstanding", "remaining"
            metric_value INTEGER NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        );

        /* Weighted-average exercise price lives in a separate table to add an extra hop. */
        CREATE TABLE plan_prices (
            price_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id      INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            weighted_avg_price REAL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate core plan descriptions
    # ------------------------------------------------------------------
    plans = [
        (
            "Equity Compensation Plan Approved by Security Holders",
            1,           # approved by security holders = yes
            2011,
            "Huntington Ingalls Industries",
        ),
        (
            "Equity Compensation Plan Not Approved by Security Holders",
            0,
            2011,
            "Huntington Ingalls Industries",
        ),
        # A couple of additional, irrelevant plans to confuse naïve agents
        (
            "Phantom Stock Plan 2020",
            1,
            2020,
            "Huntington Ingalls Industries",
        ),
        (
            "Deferred Compensation Plan",
            0,
            2010,
            "Huntington Ingalls Industries",
        ),
    ]
    cur.executemany(
        """
        INSERT INTO plans (plan_name, approved_by_security_holders, inception_year, issuer)
        VALUES (?,?,?,?);
        """,
        plans,
    )

    # Helper: map plan name -> id
    cur.execute("SELECT plan_id, plan_name FROM plans;")
    plan_id_lookup = {name: pid for (pid, name) in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert yearly metrics for each plan (2013 for the scenario + noise)
    # ------------------------------------------------------------------
    metric_rows = [
        # --- True facts needed to compute the desired answer (fiscal year 2013) ---
        (plan_id_lookup["Equity Compensation Plan Approved by Security Holders"], 2013, "outstanding", 2_956_907),
        (plan_id_lookup["Equity Compensation Plan Approved by Security Holders"], 2013, "remaining",   2_786_760),
        (plan_id_lookup["Equity Compensation Plan Not Approved by Security Holders"], 2013, "outstanding", 2_014),
        (plan_id_lookup["Equity Compensation Plan Not Approved by Security Holders"], 2013, "remaining",   2_014),
    ]

    # Add irrelevant / distracting data for other fiscal years & plans
    random.seed(42)
    for plan_name in [
        "Equity Compensation Plan Approved by Security Holders",
        "Equity Compensation Plan Not Approved by Security Holders",
        "Phantom Stock Plan 2020",
        "Deferred Compensation Plan",
    ]:
        plan_id = plan_id_lookup[plan_name]
        for year in (2011, 2012, 2014, 2015, 2020, 2023):
            for metric_type in ("outstanding", "remaining"):
                metric_rows.append(
                    (
                        plan_id,
                        year,
                        metric_type,
                        random.randint(1_000, 5_000_000),  # totally synthetic noise
                    )
                )

    cur.executemany(
        """
        INSERT INTO plan_metrics (plan_id, fiscal_year, metric_type, metric_value)
        VALUES (?,?,?,?);
        """,
        metric_rows,
    )

    # ------------------------------------------------------------------
    # Insert exercise-price information (again with some irrelevant noise)
    # ------------------------------------------------------------------
    price_rows = [
        (plan_id_lookup["Equity Compensation Plan Approved by Security Holders"], 2013, 35.01),
        (plan_id_lookup["Equity Compensation Plan Not Approved by Security Holders"], 2013, None),
    ]

    for plan_name in (
        "Equity Compensation Plan Approved by Security Holders",
        "Phantom Stock Plan 2020",
        "Deferred Compensation Plan",
    ):
        plan_id = plan_id_lookup[plan_name]
        for year in (2012, 2014, 2020, 2023):
            price_rows.append((plan_id, year, round(random.uniform(10, 75), 2)))

    cur.executemany(
        """
        INSERT INTO plan_prices (plan_id, fiscal_year, weighted_avg_price)
        VALUES (?,?,?);
        """,
        price_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
