import argparse
import random
import sqlite3

# --------------------------------------------------------------------------------------
# Augmented Synthetic Finance DB Generator
# --------------------------------------------------------------------------------------
# This script builds a richer SQLite schema than the minimal version.  Data required to
# answer the target question (2013 Q2 net margin) are present, but a variety of extra
# years/metrics are injected to increase the search space and make the environment more
# challenging for an agent.
# --------------------------------------------------------------------------------------


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop in dependency order so reruns are idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS income_metrics;
        DROP TABLE IF EXISTS metric_definitions;
        DROP TABLE IF EXISTS quarters;
        """
    )

    # Dimension table with one row per fiscal quarter
    cur.execute(
        """
        CREATE TABLE quarters (
            quarter_id INTEGER PRIMARY KEY,
            year       INTEGER NOT NULL,
            quarter    INTEGER NOT NULL,        -- 1-4
            start_date TEXT,
            end_date   TEXT,
            UNIQUE(year, quarter)
        )
        """
    )

    # Lookup for metric codes -> human readable names
    cur.execute(
        """
        CREATE TABLE metric_definitions (
            metric_code TEXT PRIMARY KEY,
            metric_name TEXT NOT NULL UNIQUE,
            category    TEXT
        )
        """
    )

    # Fact table with the actual numeric values
    cur.execute(
        """
        CREATE TABLE income_metrics (
            quarter_id  INTEGER NOT NULL,
            metric_code TEXT    NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY(quarter_id, metric_code),
            FOREIGN KEY (quarter_id)  REFERENCES quarters(quarter_id),
            FOREIGN KEY (metric_code) REFERENCES metric_definitions(metric_code)
        )
        """
    )
    conn.commit()


def populate_quarters(conn: sqlite3.Connection, start_year: int = 2012, end_year: int = 2014):
    """Insert rows for every quarter between *start_year* and *end_year* inclusive."""
    cur = conn.cursor()
    qid = 1
    for yr in range(start_year, end_year + 1):
        for q in range(1, 5):
            # Naïve date stamps just for flavour, not used in computations
            start_date = f"{yr}-{(q - 1) * 3 + 1:02d}-01"
            end_month = q * 3
            end_date = f"{yr}-{end_month:02d}-30"
            cur.execute(
                "INSERT INTO quarters (quarter_id, year, quarter, start_date, end_date) VALUES (?,?,?,?,?)",
                (qid, yr, q, start_date, end_date),
            )
            qid += 1
    conn.commit()


def populate_metric_definitions(conn: sqlite3.Connection):
    cur = conn.cursor()
    metrics = [
        ("REV_SALES", "Sales and Service Revenues", "revenue"),
        ("OP_INC", "Operating Income", "profitability"),
        ("NET_INC", "Net Earnings", "profitability"),
        ("EBITDA", "EBITDA", "profitability"),
        ("COST_GDS", "Cost of Goods Sold", "expense"),
        ("RND_EXP", "Research & Development Expense", "expense"),
    ]
    cur.executemany(
        "INSERT INTO metric_definitions (metric_code, metric_name, category) VALUES (?,?,?)",
        metrics,
    )
    conn.commit()


def populate_income_metrics(conn: sqlite3.Connection):
    random.seed(0)  # deterministic noise for reproducibility
    cur = conn.cursor()

    # Ground-truth figures extracted from the scenario (in millions USD)
    scenario_numbers = {
        (2013, 1): (1562, 95),
        (2013, 2): (1683, 116),
        (2013, 3): (1637, 127),
        (2013, 4): (1938, 174),
    }

    cur.execute("SELECT quarter_id, year, quarter FROM quarters")
    for quarter_id, yr, qtr in cur.fetchall():
        if (yr, qtr) in scenario_numbers:
            sales, op_inc = scenario_numbers[(yr, qtr)]
        else:
            # Fabricate distractor data
            sales = random.uniform(1400, 2200)
            op_inc = sales * random.uniform(0.04, 0.08)

        # Core metrics required for the task
        cur.execute(
            "INSERT INTO income_metrics (quarter_id, metric_code, value) VALUES (?,?,?)",
            (quarter_id, "REV_SALES", sales),
        )
        cur.execute(
            "INSERT INTO income_metrics (quarter_id, metric_code, value) VALUES (?,?,?)",
            (quarter_id, "OP_INC", op_inc),
        )

        # Additional noisy metrics to increase problem complexity
        extras = [
            ("NET_INC", op_inc - random.uniform(10, 30)),
            ("EBITDA", op_inc + random.uniform(20, 40)),
            ("COST_GDS", sales - op_inc - random.uniform(100, 200)),
        ]
        for code, val in extras:
            cur.execute(
                "INSERT INTO income_metrics (quarter_id, metric_code, value) VALUES (?,?,?)",
                (quarter_id, code, val),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Filename for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        build_schema(conn)
        populate_quarters(conn)
        populate_metric_definitions(conn)
        populate_income_metrics(conn)
        print(f"Augmented synthetic database successfully written to {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
