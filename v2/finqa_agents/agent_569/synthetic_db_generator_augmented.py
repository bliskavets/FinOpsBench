import argparse
import sqlite3
from pathlib import Path
from random import uniform, seed

# -----------------------------------------------------------------------------
# Augmented Synthetic Database Generator
# -----------------------------------------------------------------------------
# This version creates a more elaborate schema than the minimal environment.
# It introduces multiple companies, a separate metrics dimension table, and a
# fact table that stores yearly values per (company, metric) combination.  A
# few extra, irrelevant tables/rows are also added to increase the search space
# for an agent.
# -----------------------------------------------------------------------------

DEFAULT_DB_NAME = "synthetic_finance.db"

# Deterministic randomness so that the generated DB is reproducible
seed(42)

def build_database(db_path: Path):
    """Create and populate the augmented SQLite database."""

    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # Drop objects if they already exist (idempotency)
        # ------------------------------------------------------------------
        cur.executescript(
            """
            DROP TABLE IF EXISTS metric_values;
            DROP TABLE IF EXISTS metrics;
            DROP TABLE IF EXISTS companies;
            DROP TABLE IF EXISTS economic_indicators;      -- distraction table
            """
        )

        # ------------------------------------------------------------------
        # Create core tables
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE companies (
                id      INTEGER PRIMARY KEY,
                name    TEXT UNIQUE NOT NULL
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE metrics (
                id          INTEGER PRIMARY KEY,
                metric_code TEXT UNIQUE NOT NULL,
                description TEXT
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE metric_values (
                company_id  INTEGER NOT NULL,
                metric_id   INTEGER NOT NULL,
                year        INTEGER NOT NULL,
                value       REAL    NOT NULL,
                PRIMARY KEY (company_id, metric_id, year),
                FOREIGN KEY (company_id) REFERENCES companies(id),
                FOREIGN KEY (metric_id)  REFERENCES metrics(id)
            )
            """
        )

        # ------------------------------------------------------------------
        # (Optional) extra table with noisy, irrelevant data
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE economic_indicators (
                country TEXT,
                indicator TEXT,
                year INTEGER,
                value REAL
            )
            """
        )

        # ------------------------------------------------------------------
        # Insert dimension data
        # ------------------------------------------------------------------
        companies = [
            (1, "Entergy Corporation"),
            (2, "Alpha Energy Inc."),
            (3, "Beta Power LLC"),
        ]
        cur.executemany("INSERT INTO companies(id, name) VALUES (?, ?)", companies)

        metrics = [
            (1, "DEBT_TO_CAPITAL", "Debt-to-capital ratio (percent)"),
            (2, "NET_DEBT_TO_NET_CAPITAL", "Net debt to net capital ratio (percent)"),
            (3, "CASH_EFFECT_ON_DEBT", "Effect of subtracting cash from debt (percent)"),
            # some extra, unused metrics
            (4, "CURRENT_RATIO", "Current ratio"),
            (5, "QUICK_RATIO", "Quick ratio"),
        ]
        cur.executemany(
            "INSERT INTO metrics(id, metric_code, description) VALUES (?, ?, ?)",
            metrics,
        )

        # ------------------------------------------------------------------
        # Helper to get IDs quickly
        # ------------------------------------------------------------------
        def company_id(name: str) -> int:
            return next(cid for cid, n in companies if n == name)

        def metric_id(code: str) -> int:
            return next(mid for mid, c, _ in metrics if c == code)

        # ------------------------------------------------------------------
        # Insert the fact rows that matter (Entergy, 2007-2009)
        # ------------------------------------------------------------------
        important_rows = [
            # company_id, metric_id, year, value
            (company_id("Entergy Corporation"), metric_id("DEBT_TO_CAPITAL"), 2007, 57.6),
            (company_id("Entergy Corporation"), metric_id("DEBT_TO_CAPITAL"), 2008, 59.7),
            (company_id("Entergy Corporation"), metric_id("DEBT_TO_CAPITAL"), 2009, 57.3),

            (company_id("Entergy Corporation"), metric_id("NET_DEBT_TO_NET_CAPITAL"), 2007, 54.7),
            (company_id("Entergy Corporation"), metric_id("NET_DEBT_TO_NET_CAPITAL"), 2008, 55.6),
            (company_id("Entergy Corporation"), metric_id("NET_DEBT_TO_NET_CAPITAL"), 2009, 53.5),

            (company_id("Entergy Corporation"), metric_id("CASH_EFFECT_ON_DEBT"), 2007, 2.9),
            (company_id("Entergy Corporation"), metric_id("CASH_EFFECT_ON_DEBT"), 2008, 4.1),
            (company_id("Entergy Corporation"), metric_id("CASH_EFFECT_ON_DEBT"), 2009, 3.8),
        ]

        cur.executemany(
            "INSERT INTO metric_values(company_id, metric_id, year, value) VALUES (?, ?, ?, ?)",
            important_rows,
        )

        # ------------------------------------------------------------------
        # Insert a bunch of *noise* rows for other companies & extra metrics
        # ------------------------------------------------------------------
        noise_rows = []
        for comp in ["Alpha Energy Inc.", "Beta Power LLC"]:
            cid = company_id(comp)
            for mid, code, _ in metrics:
                for yr in range(2005, 2011):
                    # Make up some vaguely plausible values
                    base = uniform(40.0, 70.0)
                    val = round(base + uniform(-5.0, 5.0), 1)
                    noise_rows.append((cid, mid, yr, val))
        cur.executemany(
            "INSERT INTO metric_values(company_id, metric_id, year, value) VALUES (?, ?, ?, ?)",
            noise_rows,
        )

        # ------------------------------------------------------------------
        # Insert irrelevant economic indicators
        # ------------------------------------------------------------------
        econ_rows = [
            ("USA", "GDP_GROWTH", 2008, -0.1),
            ("USA", "GDP_GROWTH", 2009, -2.5),
            ("Canada", "CPI", 2009, 1.3),
            ("Mexico", "UNEMPLOYMENT", 2008, 4.9),
        ]
        cur.executemany(
            "INSERT INTO economic_indicators(country, indicator, year, value) VALUES (?, ?, ?, ?)",
            econ_rows,
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_NAME,
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
