import argparse
import os
import random
import sqlite3
from pathlib import Path


def create_augmented_database(db_path: str):
    """Create a more elaborate SQLite schema with extra (distractor) data.

    The augmented schema intentionally splits information into multiple
    relational tables and introduces many irrelevant rows/metrics so
    that the agent has to take several hops – it cannot simply scan one
    small table to answer the question.
    """
    # Ensure directory exists & start from a clean slate
    path_obj = Path(db_path).expanduser().resolve()
    path_obj.parent.mkdir(parents=True, exist_ok=True)

    if path_obj.exists():
        os.remove(path_obj)

    conn = sqlite3.connect(path_obj)
    cur = conn.cursor()

    # ---------------------- Schema definition ----------------------
    cur.executescript(
        """
        CREATE TABLE years (
            year INTEGER PRIMARY KEY
        );

        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE metric_values (
            year INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value REAL NOT NULL, -- stored in thousands of USD
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY (year)   REFERENCES years(year),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # ---------------------- Data population ------------------------
    # 1) Years – we'll add a wider range than actually necessary
    years = list(range(1998, 2006))  # 1998-2005 inclusive
    cur.executemany("INSERT INTO years(year) VALUES (?)", [(y,) for y in years])

    # 2) Metrics – include many irrelevant ones
    metric_meta = [
        ("basic_net_income_available_for_common_shares", "Net income attributable to common shareholders (basic)."),
        ("diluted_net_income_available_for_common_shares", "Diluted figure of the same metric."),
        ("revenues", "Total company revenues."),
        ("operating_expenses", "Operating expenses."),
        ("assets", "Total assets."),
        ("liabilities", "Total liabilities."),
        # Additional red-herring metrics
        ("cash_flow_from_operations", "CFO."),
        ("ebitda", "Earnings before interest, taxes, depreciation and amortization."),
    ]
    cur.executemany(
        "INSERT INTO metrics(name, description) VALUES (?, ?)", metric_meta
    )

    # Fetch metric_id for later inserts
    cur.execute("SELECT metric_id, name FROM metrics")
    metric_id_map = {name: m_id for m_id, name in cur.fetchall()}

    # 3) Populate values – real numbers for the target metric, random noise for others
    def rnd(scale=1_000):
        """Helper to generate a random distractor value."""
        return round(random.uniform(50_000, 500_000) / scale, 2) * scale

    target_values = {
        2000: 212_958,
        2001: 229_967,
        2002: 161_272,
    }

    rows_to_insert = []
    for yr in years:
        # Insert the *true* metric where available
        if yr in target_values:
            rows_to_insert.append(
                (yr, metric_id_map["basic_net_income_available_for_common_shares"], target_values[yr])
            )
        # For other years, add a plausible synthetic figure to avoid conspicuous gaps
        else:
            synthetic_val = rnd()
            rows_to_insert.append(
                (yr, metric_id_map["basic_net_income_available_for_common_shares"], synthetic_val)
            )

        # Insert distractor metrics for every year
        for metric in (
            "diluted_net_income_available_for_common_shares",
            "revenues",
            "operating_expenses",
            "assets",
            "liabilities",
            "cash_flow_from_operations",
            "ebitda",
        ):
            # Put a random-ish but consistent value per year/metric
            val = rnd(scale=10_000 if metric in ("assets", "liabilities") else 1_000)
            rows_to_insert.append((yr, metric_id_map[metric], val))

    cur.executemany(
        "INSERT INTO metric_values(year, metric_id, value) VALUES (?, ?, ?)",
        rows_to_insert,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB for the Duke Realty task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
