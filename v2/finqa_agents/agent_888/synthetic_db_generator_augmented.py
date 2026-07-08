import argparse
import random
import sqlite3
from pathlib import Path

# Deterministic random seed for reproducibility – we purposely create *many* extra
# companies so that the DB becomes considerably noisier than the minimal version.
SEED = 42
random.seed(SEED)

# ---------------------------------------------------------------------------
# Ground-truth figures for FIS – these are the *only* numbers that matter for
# the final answer. Every other number we will generate synthetically.
# ---------------------------------------------------------------------------
GROUND_TRUTH = {
    "fidelity national information services inc .": {
        "12/07": 100.00,
        "12/08": 70.08,
        "12/09": 101.93,
        "12/10": 120.01,
        "12/11": 117.34,
        "12/12": 157.38,
    }
}

# Periods that will exist in the DB.  The label format remains identical to the
# markdown table.
PERIOD_LABELS = ["12/07", "12/08", "12/09", "12/10", "12/11", "12/12"]

# We will enrich the DB with 15 irrelevant companies so that the agent has to
# correctly identify FIS among the crowd.
IRRELEVANT_COMPANY_NAMES = [
    "alpha technologies ltd.",
    "beta payment systems corp.",
    "gamma financial holdings",  # … deliberately finance-sounding names
    "delta data processing inc.",
    "epsilon cloud services plc",
    "zeta international",
    "eta software group",
    "theta outsourcing solutions",
    "iota fintech innovations",
    "kappa analytics llc",
    "lambda global ventures",
    "mu securities",  # and so on
    "nu information systems",
    "xi capital partners",
    "omicron processing & services"
]

# ---------------------------------------------------------------------------
# Helper functions for random synthetic values (only for irrelevant companies)
# ---------------------------------------------------------------------------

def _random_index_series():
    """Return a dict period_label -> float starting at exactly 100 for 12/07 and
    then meandering randomly. The numbers have *no* bearing on the answer but
    will confuse an uninformed agent.
    """
    series = {"12/07": 100.0}
    prev = 100.0
    for label in PERIOD_LABELS[1:]:
        # Random walk – stay within ±80% of the initial value.
        change = random.uniform(-20, 60)  # rough range [-20, +60]
        prev = max(20, prev + change)     # do not go below 20
        series[label] = round(prev, 2)
    return series

# Build complete RAW_DATA for every company that will be inserted in the DB.
RAW_DATA = {}
RAW_DATA.update(GROUND_TRUTH)
for name in IRRELEVANT_COMPANY_NAMES:
    RAW_DATA[name] = _random_index_series()

# Simple alias map – we deliberately add a few aliases for FIS plus random
# aliases for other companies so that name resolution always requires care.
ALIASES = {
    "fidelity national information services inc .": ["fis", "fidelity-nis", "fidelity national"],
}
for cname in IRRELEVANT_COMPANY_NAMES:
    # Every irrelevant company gets exactly one alias which is the first word.
    ALIASES[cname] = [cname.split()[0]]

# ---------------------------------------------------------------------------
# SQL helpers – we namespace table names slightly differently from the initial
# version to increase schema complexity.
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE,
            ticker  TEXT,             -- optional noise column
            sector  TEXT              --   "         "
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE company_aliases (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            alias       TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT NOT NULL UNIQUE,   -- e.g. '12/12'
            end_date    TEXT                   -- ISO date, not used here
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE shareholder_index_values (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            period_id   INTEGER NOT NULL,
            index_value REAL    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id),
            FOREIGN KEY(period_id)  REFERENCES periods(id)
        );
        """
    )

    conn.commit()


def populate_periods(conn: sqlite3.Connection):
    cur = conn.cursor()
    pid_map = {}
    for label in PERIOD_LABELS:
        cur.execute("INSERT INTO periods (label) VALUES (?)", (label,))
        pid_map[label] = cur.lastrowid
    conn.commit()
    return pid_map


def populate_companies_and_data(conn: sqlite3.Connection, pid_map):
    cur = conn.cursor()

    # Insert each company
    company_id_map = {}
    for company_name, series in RAW_DATA.items():
        sector = random.choice(["FinTech", "Payments", "IT Services", "Consulting"])
        cur.execute(
            "INSERT INTO companies (name, sector) VALUES (?, ?)", (company_name, sector)
        )
        cid = cur.lastrowid
        company_id_map[company_name] = cid

        # Any existing aliases
        for a in ALIASES.get(company_name, []):
            cur.execute(
                "INSERT INTO company_aliases (company_id, alias) VALUES (?, ?)", (cid, a.lower())
            )

        # Insert the index values row-by-row
        for period_label, val in series.items():
            cur.execute(
                """
                INSERT INTO shareholder_index_values (company_id, period_id, index_value)
                VALUES (?, ?, ?)
                """,
                (cid, pid_map[period_label], val),
            )

    conn.commit()


def main(output_path: str):
    # Ensure parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Wipe any existing DB to make sure we always have the fresh augmented one
    if Path(output_path).exists():
        Path(output_path).unlink()

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        pid_map = populate_periods(conn)
        populate_companies_and_data(conn, pid_map)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where the sqlite DB will be stored")
    args = parser.parse_args()
    main(args.output)
