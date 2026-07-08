import argparse
import os
import sqlite3
from datetime import date


def create_augmented_database(db_path: str):
    """Create a more elaborate SQLite database that still contains the
    information required to compute the percentage change in the weighted
    average pension discount rate between 2010 and 2011, but with additional
    structure and distracting data.
    """
    # Replace any existing DB so runs are idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Core entity table: retirement plans
    cur.execute(
        """
        CREATE TABLE plans (
            plan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_type   TEXT NOT NULL,   -- e.g. "pension", "other_postretirement"
            category    TEXT,            -- e.g. "qualified", "non-qualified"
            is_active   INTEGER DEFAULT 1,
            inception   TEXT,
            notes       TEXT
        );
        """
    )

    # 2. Assumptions table stores different numeric assumptions by year
    cur.execute(
        """
        CREATE TABLE assumptions (
            assumption_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id         INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            assumption_type TEXT NOT NULL,  -- e.g. "discount_rate", "expected_return"
            value_percent   REAL NOT NULL,
            source          TEXT,
            effective_date  TEXT,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    # 3. Extra noisy tables to increase complexity ---------------------------------
    cur.execute(
        """
        CREATE TABLE macro_economic_scenarios (
            scenario_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            scenario    TEXT NOT NULL,
            gdp_growth  REAL,
            inflation   REAL,
            unemployment REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yield_curves (
            curve_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            date         TEXT NOT NULL,
            tenor_years  INTEGER NOT NULL,
            yield        REAL NOT NULL
        );
        """
    )

    # -----------------------------------------------------------------------------
    # Populate core "plans" table
    plans = [
        ("pension", "qualified", 1, "1980-01-01", "Primary defined-benefit pension plan"),
        ("other_postretirement", "qualified", 1, "1985-01-01", "Healthcare & life-insurance OPEB"),
        ("executive_retirement", "non-qualified", 1, "1995-01-01", "Executive supplemental plan"),
        ("supplemental_pension", "non-qualified", 0, "1970-01-01", "Frozen supplemental plan")
    ]
    cur.executemany(
        """
        INSERT INTO plans (plan_type, category, is_active, inception, notes)
        VALUES (?,?,?,?,?);
        """,
        plans,
    )

    # Fetch plan_ids after insert so we can reference them
    cur.execute("SELECT plan_id, plan_type FROM plans;")
    plan_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Helper to add assumption rows
    def add_assumption_rows(plan_key: str, assumption_type: str, year_to_value: dict):
        pid = plan_id_map[plan_key]
        rows = [
            (
                pid,
                yr,
                assumption_type,
                val,
                "synthetic generator",  # source
                str(date(yr, 12, 31)),   # effective date end of year
            )
            for yr, val in year_to_value.items()
        ]
        cur.executemany(
            """
            INSERT INTO assumptions
                (plan_id, year, assumption_type, value_percent, source, effective_date)
            VALUES (?,?,?,?,?,?);
            """,
            rows,
        )

    # Insert the critical discount rates for the pension plan
    add_assumption_rows(
        "pension",
        "discount_rate",
        {
            2008: 6.25,
            2009: 6.10,
            2010: 5.84,  # crucial value
            2011: 5.23,  # crucial value
            2012: 4.95,
        },
    )

    # Insert some irrelevant discount rates for other plans
    add_assumption_rows(
        "other_postretirement",
        "discount_rate",
        {2009: 5.95, 2010: 5.58, 2011: 4.94, 2012: 4.60},
    )
    add_assumption_rows(
        "executive_retirement",
        "discount_rate",
        {2010: 5.70, 2011: 5.10},
    )

    # Insert expected return assumptions (noise plus possibly useful later)
    add_assumption_rows(
        "pension",
        "expected_return",
        {2010: 8.50, 2011: 8.25, 2012: 8.00},
    )

    # Populate macro scenarios (pure noise)
    macro_rows = [
        (2009, "baseline", 2.1, 1.8, 7.5),
        (2010, "baseline", 2.6, 1.7, 7.1),
        (2011, "baseline", 1.8, 3.1, 8.3),
        (2011, "adverse", 0.4, 4.0, 9.0),
    ]
    cur.executemany(
        "INSERT INTO macro_economic_scenarios (year, scenario, gdp_growth, inflation, unemployment) VALUES (?,?,?,?,?);",
        macro_rows,
    )

    # Populate a few yield curve points (more noise)
    yield_rows = [
        ("2011-12-31", 5, 1.55),
        ("2011-12-31", 10, 2.00),
        ("2011-12-31", 30, 3.00),
        ("2010-12-31", 5, 2.15),
        ("2010-12-31", 10, 3.30),
        ("2010-12-31", 30, 4.35),
    ]
    cur.executemany(
        "INSERT INTO yield_curves (date, tenor_years, yield) VALUES (?,?,?);",
        yield_rows,
    )

    # Helpful indexes for performance (and as hints for agents)
    cur.execute("CREATE INDEX idx_assumptions_plan_year ON assumptions(plan_id, year);")
    cur.execute("CREATE INDEX idx_assumptions_type ON assumptions(assumption_type);")

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database should be written.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
