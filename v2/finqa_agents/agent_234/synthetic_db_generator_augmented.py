import argparse
import sqlite3
from pathlib import Path

"""
This **augmented** database generator builds a richer synthetic SQLite schema for
our pension-expense scenario.  
Compared with the minimal schema (single table) used in the first part of the
environment, here we split the information into several inter-related tables and
add a handful of completely unrelated tables so that an agent has to navigate a
larger search space.  
Even though the schema is larger, the key data that lets us answer the
question:
    "Does a 0.5% decrease in discount rate have a greater impact on pension
    expense than a 0.5% decrease in expected long-term return on assets?"
are preserved under the 2008 scenario.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing tables so the script is idempotent
    # ------------------------------------------------------------------
    tables_to_drop = [
        "impacts",
        "assumptions",
        "scenarios",
        "pronouncements",
        "employees",
        "market_indices",
    ]
    for t in tables_to_drop:
        cur.execute(f"DROP TABLE IF EXISTS {t}")

    # ------------------------------------------------------------------
    # Core schema – split into three tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE scenarios (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            name        TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE assumptions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            type        TEXT NOT NULL -- e.g. DISCOUNT_RATE, RETURN_ON_ASSETS, PAYROLL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE impacts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id   INTEGER NOT NULL,
            assumption_id INTEGER NOT NULL,
            impact_millions REAL NOT NULL,
            FOREIGN KEY (scenario_id)   REFERENCES scenarios(id),
            FOREIGN KEY (assumption_id) REFERENCES assumptions(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Additional, irrelevant tables to distract an agent
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE pronouncements (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT NOT NULL,
            description TEXT NOT NULL,
            issue_year  INTEGER NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE employees (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL,
            hire_date TEXT NOT NULL,
            salary    REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE market_indices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name  TEXT NOT NULL,
            date        TEXT NOT NULL,
            close_value REAL NOT NULL
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate core tables
    # ------------------------------------------------------------------
    # Scenarios
    scenarios = [
        (2008, "Baseline-2008"),
        (2009, "Baseline-2009"),
        (2010, "Stress-2010"),
    ]
    cur.executemany("INSERT INTO scenarios (year, name) VALUES (?, ?)", scenarios)

    # Fetch scenario IDs so we can reference them later
    cur.execute("SELECT id, name FROM scenarios")
    scenario_ids = {name: sid for sid, name in cur.fetchall()}

    # Assumptions
    assumptions = [
        ("0.5% decrease in discount rate", "DISCOUNT_RATE"),
        ("0.5% decrease in expected long-term return on assets", "RETURN_ON_ASSETS"),
        ("0.5% increase in compensation rate", "PAYROLL"),
        ("0.5% increase in discount rate", "DISCOUNT_RATE"),
        ("1% increase in expected long-term return on assets", "RETURN_ON_ASSETS"),
    ]
    cur.executemany("INSERT INTO assumptions (description, type) VALUES (?, ?)", assumptions)

    # Fetch assumption IDs to build the impacts table
    cur.execute("SELECT id, description FROM assumptions")
    assumption_ids = {desc: aid for aid, desc in cur.fetchall()}

    # Impacts – include multiple scenarios for noise
    impacts = [
        # 2008 – the values that matter for the question
        (scenario_ids["Baseline-2008"], assumption_ids["0.5% decrease in discount rate"], 1.0),
        (scenario_ids["Baseline-2008"], assumption_ids["0.5% decrease in expected long-term return on assets"], 10.0),
        (scenario_ids["Baseline-2008"], assumption_ids["0.5% increase in compensation rate"], 2.0),
        # 2009 – different numbers so that an agent must pick the right scenario
        (scenario_ids["Baseline-2009"], assumption_ids["0.5% decrease in discount rate"], 5.0),
        (scenario_ids["Baseline-2009"], assumption_ids["0.5% decrease in expected long-term return on assets"], 3.0),
        # 2010 – stress scenario, even more distracting
        (scenario_ids["Stress-2010"], assumption_ids["0.5% decrease in discount rate"], 12.0),
        (scenario_ids["Stress-2010"], assumption_ids["0.5% decrease in expected long-term return on assets"], 8.0),
    ]
    cur.executemany(
        "INSERT INTO impacts (scenario_id, assumption_id, impact_millions) VALUES (?, ?, ?)",
        impacts,
    )

    # ------------------------------------------------------------------
    # Populate irrelevant tables with dummy data
    # ------------------------------------------------------------------
    pronouncements_rows = [
        ("SFAS 141R", "Business Combinations", 2007),
        ("SFAS 157", "Fair Value Measurements", 2006),
        ("FIN 48", "Accounting for Uncertainty in Income Taxes", 2006),
    ]
    cur.executemany(
        "INSERT INTO pronouncements (code, description, issue_year) VALUES (?, ?, ?)",
        pronouncements_rows,
    )

    employees_rows = [
        ("Alice", "2005-04-12", 95000),
        ("Bob", "2007-11-01", 87000),
        ("Carlos", "2003-06-30", 105000),
    ]
    cur.executemany(
        "INSERT INTO employees (name, hire_date, salary) VALUES (?, ?, ?)",
        employees_rows,
    )

    market_rows = [
        ("S&P 500", "2008-12-31", 903.25),
        ("Dow Jones", "2008-12-31", 8776.39),
        ("NASDAQ", "2008-12-31", 1577.03),
    ]
    cur.executemany(
        "INSERT INTO market_indices (index_name, date, close_value) VALUES (?, ?, ?)",
        market_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Augmented synthetic DB generator for the pension-expense scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()
