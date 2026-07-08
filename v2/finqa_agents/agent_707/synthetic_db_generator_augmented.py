import argparse
import sqlite3
from pathlib import Path
import random


def create_schema(cur):
    """Create a more granular star-schema-like layout that stores operating–lease
    metrics along a *Year* dimension and a *Metric* dimension.  We also create
    a couple of completely unrelated tables to distract naïve agents.
    """

    # Drop any pre-existing objects for idempotency
    cur.execute("DROP TABLE IF EXISTS LeaseMetricFactAdjustment;")
    cur.execute("DROP TABLE IF EXISTS LeaseMetricFact;")
    cur.execute("DROP TABLE IF EXISTS LeaseMetric;")
    cur.execute("DROP TABLE IF EXISTS FiscalYear;")
    cur.execute("DROP TABLE IF EXISTS FinancialGuarantee;")
    cur.execute("DROP TABLE IF EXISTS LegalCase;")

    # Dimension tables
    cur.execute(
        """
        CREATE TABLE FiscalYear (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE LeaseMetric (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name   TEXT    NOT NULL UNIQUE,
            metric_group  TEXT,
            notes         TEXT
        );
        """
    )

    # Fact table (many-to-many relationship between FiscalYear and LeaseMetric)
    cur.execute(
        """
        CREATE TABLE LeaseMetricFact (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id      INTEGER NOT NULL,
            metric_id    INTEGER NOT NULL,
            amount_mn    REAL    NOT NULL,
            FOREIGN KEY (year_id)   REFERENCES FiscalYear(id),
            FOREIGN KEY (metric_id) REFERENCES LeaseMetric(id)
        );
        """
    )

    # A silly adjustments table: each fact can have 0..n row-level adjustments
    cur.execute(
        """
        CREATE TABLE LeaseMetricFactAdjustment (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fact_id         INTEGER NOT NULL,
            adjustment_type TEXT,
            adjustment_val  REAL,
            FOREIGN KEY (fact_id) REFERENCES LeaseMetricFact(id)
        );
        """
    )

    # Completely unrelated distraction tables -----------------------------
    cur.execute(
        """
        CREATE TABLE FinancialGuarantee (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            counterparty TEXT,
            guarantee_usd REAL,
            maturity_year INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE LegalCase (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            state     TEXT,
            case_type TEXT,
            status    TEXT
        );
        """
    )


def populate_dimension_tables(cur):
    """Insert rows into *FiscalYear* and *LeaseMetric* dimensions."""
    years = list(range(2004, 2011))  # 2004 → 2010 inclusive
    cur.executemany("INSERT INTO FiscalYear (fiscal_year) VALUES (?);", [(y,) for y in years])

    metrics = [
        ("minimum rental", "operating lease", "original: minimum rental (a) from footnotes"),
        ("contingent rental", "operating lease", None),
        ("sublease rentals", "operating lease", None),
        ("net rental expense", "operating lease aggregate", None),
        # extra unrelated (noise) metrics
        ("equipment rental", "capex", None),
        ("pipeline throughput fee", "midstream", None),
    ]
    cur.executemany(
        "INSERT INTO LeaseMetric (metric_name, metric_group, notes) VALUES (?, ?, ?);",
        metrics,
    )


def _year_id(cur, year: int) -> int:
    cur.execute("SELECT id FROM FiscalYear WHERE fiscal_year = ?;", (year,))
    return cur.fetchone()[0]


def _metric_id(cur, name: str) -> int:
    cur.execute("SELECT id FROM LeaseMetric WHERE metric_name = ?;", (name,))
    return cur.fetchone()[0]


def populate_fact_table(cur):
    """Insert the numeric amounts for each metric / year pair – we embed the
    true values necessary for the task and sprinkle a bunch of irrelevant
    facts so that the DB looks more realistic and *noisier*.
    """

    # Canonical figures for the *minimum rental* metric (in millions)
    min_rental_amounts = {
        2004: 150.0,
        2005: 160.0,
        2006: 172.0,
        2007: 209.0,
        2008: 245.0,
        2009: 250.0,
        2010: 260.0,
    }

    # Other metrics → generate pseudo-random but stable amounts
    random.seed(42)

    other_metric_names = [
        "contingent rental",
        "sublease rentals",
        "net rental expense",
        "equipment rental",
        "pipeline throughput fee",
    ]

    # Helper caches
    metric_id_cache = {}
    for m in other_metric_names + ["minimum rental"]:
        metric_id_cache[m] = _metric_id(cur, m)

    # Insert *all* facts (no adjustments yet)
    for year in range(2004, 2011):
        y_id = _year_id(cur, year)

        # 1️⃣  Minimum rental – the authentic values we care about
        m_id = metric_id_cache["minimum rental"]
        cur.execute(
            "INSERT INTO LeaseMetricFact (year_id, metric_id, amount_mn) VALUES (?, ?, ?);",
            (y_id, m_id, min_rental_amounts[year]),
        )

        # 2️⃣  Other metrics – noisy synthetic data
        for m_name in other_metric_names:
            m_id = metric_id_cache[m_name]
            # Generate a stable pseudo-random value around a base
            base = 30 if "rental" in m_name else 100
            val = round(base + random.uniform(-5, 5) + 0.5 * (year - 2004), 1)
            cur.execute(
                "INSERT INTO LeaseMetricFact (year_id, metric_id, amount_mn) VALUES (?, ?, ?);",
                (y_id, m_id, val),
            )


    # 3️⃣  Add a couple of innocuous adjustments (✱ none for minimum rental ✱)
    # Example: 2007 contingent rental adjusted −1.2; 2009 equipment rental +0.8
    cur.execute("""SELECT id FROM LeaseMetricFact WHERE amount_mn <> 0 LIMIT 2""")
    fact_rows = [row[0] for row in cur.fetchall()]
    adjustments = [(-1.2, "true-up"), (0.8, "accrual-reversal")]
    for fact_id, (adj_val, adj_type) in zip(fact_rows, adjustments):
        cur.execute(
            "INSERT INTO LeaseMetricFactAdjustment (fact_id, adjustment_type, adjustment_val) VALUES (?, ?, ?);",
            (fact_id, adj_type, adj_val),
        )


def populate_distractor_tables(cur):
    """Fill unrelated tables with some dummy data so that the DB feels real."""
    guarantees = [
        ("Acme Corp", 75.0, 2014),
        ("XYZ Refining", 120.0, 2016),
        ("Foo Pipelines", 30.0, 2013),
    ]
    cur.executemany(
        "INSERT INTO FinancialGuarantee (counterparty, guarantee_usd, maturity_year) VALUES (?, ?, ?);",
        guarantees,
    )

    cases = [
        ("NY", "MTBE", "open"),
        ("NJ", "MTBE", "settled"),
        ("WV", "gasoline contamination", "pending"),
    ]
    cur.executemany("INSERT INTO LegalCase (state, case_type, status) VALUES (?, ?, ?);", cases)


def create_db(db_path: str):
    """High-level orchestrator that creates *and populates* the augmented DB."""
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_dimension_tables(cur)
    populate_fact_table(cur)
    populate_distractor_tables(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite DB",
    )
    args = parser.parse_args()

    create_db(args.output)

    print(f"[Augmented DB] synthetic_finance.db generated at: {args.output}")