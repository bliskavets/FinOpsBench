import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform, choice


# ---------------------------------------------------------------------------
# Helper functions for generating additional (distractor) data
# ---------------------------------------------------------------------------

COMPANY_NAMES = [
    "Masco Corporation",  # the only company relevant for the real answer
    "Globex Industries",
    "Initech Holdings",
    "Hooli Inc.",
    "Vandelay Exporters",
    "Acme Corporation",
]

WARRANTY_METRICS = [
    "accruals_for_warranties_issued",
    "accruals_related_to_pre_existing_warranties",
    "warranty_settlements_made",
    "warranty_other_net",
    "balance_at_january_1",
    "balance_at_december_31",
]

OTHER_FINANCIAL_METRICS = [
    "sg_and_a_expenses",
    "research_and_development",
    "operating_income",
    "gross_profit",
    "capital_expenditures",
]

START_YEAR = 2009
END_YEAR = 2014  # inclusive – supplies plenty of irrelevant rows


# ---------------------------------------------------------------------------
# Database creation & population
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    """Create a slightly more involved schema than the minimal one used before."""
    # Company master table
    cur.execute("DROP TABLE IF EXISTS company")
    cur.execute(
        """
        CREATE TABLE company (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        )
        """
    )

    # Metric dictionary table.  Each metric belongs to exactly one company and
    # can optionally be grouped into a *category* (e.g. "warranty", "opex", …).
    cur.execute("DROP TABLE IF EXISTS metric")
    cur.execute(
        """
        CREATE TABLE metric (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            name        TEXT NOT NULL,
            category    TEXT,
            UNIQUE(company_id, name),
            FOREIGN KEY (company_id) REFERENCES company(id)
        )
        """
    )

    # Yearly numeric observations for a given metric.
    cur.execute("DROP TABLE IF EXISTS yearly_financial")
    cur.execute(
        """
        CREATE TABLE yearly_financial (
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (metric_id, year),
            FOREIGN KEY (metric_id) REFERENCES metric(id)
        )
        """
    )

    # Helpful indices for faster lookup.
    cur.execute("CREATE INDEX IF NOT EXISTS idx_metric_name ON metric(name)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_yearly_metric ON yearly_financial(metric_id)")


def insert_companies_and_metrics(cur: sqlite3.Cursor):
    """Insert master data for companies and their metrics."""
    # 1) Companies
    company_ids = {}
    for name in COMPANY_NAMES:
        cur.execute("INSERT INTO company (name) VALUES (?)", (name,))
        company_ids[name] = cur.lastrowid

    # 2) Metrics (both warranty-related and assorted financial metrics)
    for company_name, cid in company_ids.items():
        # Warranty metrics only exist for Masco Corp; other firms do not expose
        # those figures (distractor).
        metrics_to_add = []
        if company_name == "Masco Corporation":
            # add all warranty metrics
            for m in WARRANTY_METRICS:
                metrics_to_add.append((cid, m, "warranty"))
        # all companies – including Masco – get generic opex metrics
        for m in OTHER_FINANCIAL_METRICS:
            metrics_to_add.append((cid, m, "financial"))

        cur.executemany(
            "INSERT INTO metric (company_id, name, category) VALUES (?, ?, ?)",
            metrics_to_add,
        )


def insert_yearly_data(cur: sqlite3.Cursor):
    """Populate yearly_financial with a mix of real and randomly generated data."""
    # Retrieve metric ids first
    cur.execute("SELECT id, name, company_id FROM metric")
    metric_rows = cur.fetchall()
    metric_lookup = {(row[1], row[2]): row[0] for row in metric_rows}

    rows_to_insert = []

    # 1) Insert TRUE values necessary for the answer
    masco_id = cur.execute("SELECT id FROM company WHERE name = ?", ("Masco Corporation",)).fetchone()[0]
    accrual_metric_id = metric_lookup[("accruals_for_warranties_issued", masco_id)]

    # True data – values drawn from the SEC filing excerpt
    rows_to_insert.extend(
        [
            (accrual_metric_id, 2011, 28.0),
            (accrual_metric_id, 2012, 42.0),
        ]
    )

    # 2) Add plausible but irrelevant data for other warranty metrics / years
    for m_name in WARRANTY_METRICS:
        m_id = metric_lookup.get((m_name, masco_id))
        if m_id is None:
            continue
        for yr in range(START_YEAR, END_YEAR + 1):
            # Skip years & metric already filled with ground-truth values.
            if (m_id, yr) in {(accrual_metric_id, 2011), (accrual_metric_id, 2012)}:
                continue
            # Randomly generate values (kept in a reasonable range)
            base = uniform(10.0, 120.0)
            rows_to_insert.append((m_id, yr, round(base, 2)))

    # 3) Insert financial data for all the other companies (complete distractor)
    cur.execute("SELECT id FROM company WHERE name != ?", ("Masco Corporation",))
    other_company_ids = [row[0] for row in cur.fetchall()]

    for cid in other_company_ids:
        for m in OTHER_FINANCIAL_METRICS:
            m_id = metric_lookup.get((m, cid))
            if m_id is None:
                continue
            for yr in range(START_YEAR, END_YEAR + 1):
                amount = uniform(50.0, 1000.0)
                rows_to_insert.append((m_id, yr, round(amount, 2)))

    # Finally, bulk insert
    cur.executemany(
        "INSERT INTO yearly_financial (metric_id, year, amount) VALUES (?, ?, ?)",
        rows_to_insert,
    )


def create_db(db_path: str):
    """Build the augmented SQLite database with a richer schema and extra noise."""
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_companies_and_metrics(cur)
    insert_yearly_data(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB (with distractors)"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
