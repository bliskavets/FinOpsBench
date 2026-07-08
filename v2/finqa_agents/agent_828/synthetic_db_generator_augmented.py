import argparse
import os
import sqlite3
from datetime import date, timedelta
import random


def create_augmented_database(db_path: str):
    """Create a richer synthetic finance DB that still contains
    the information required to answer the target question,
    but also includes many additional tables / rows to increase
    the search space complexity.
    """

    # ------------------------------------------------------------
    # Re-create DB from scratch  (easier for repeatable runs)
    # ------------------------------------------------------------
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        -- Companies participating in equity programs
        CREATE TABLE company (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker          TEXT NOT NULL,
            name            TEXT NOT NULL
        );

        -- Types of equity awards offered to employees
        CREATE TABLE equity_award (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            award_name      TEXT NOT NULL,
            award_type      TEXT NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );

        -- Valuations performed on equity awards (could be multiple per award)
        CREATE TABLE valuation (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            award_id            INTEGER NOT NULL,
            valuation_date      TEXT    NOT NULL,   -- ISO YYYY-MM-DD
            valuation_method    TEXT    NOT NULL,
            total_fair_value_mm REAL    NOT NULL,
            FOREIGN KEY(award_id) REFERENCES equity_award(id)
        );

        -- A dictionary table of allocation components to allow re-use
        CREATE TABLE allocation_component (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            component_desc  TEXT NOT NULL
        );

        -- Break-down of each valuation into components (e.g., service buckets)
        CREATE TABLE valuation_allocation (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            valuation_id        INTEGER NOT NULL,
            component_id        INTEGER NOT NULL,
            amount_mm           REAL    NOT NULL,
            FOREIGN KEY(valuation_id)  REFERENCES valuation(id),
            FOREIGN KEY(component_id)  REFERENCES allocation_component(id)
        );

        -- Irrelevant but realistic extra data to confuse the agent -----------------
        CREATE TABLE stock_price_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            price_date  TEXT    NOT NULL,
            close_price REAL    NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );

        CREATE TABLE financial_metric (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            metric_date TEXT    NOT NULL,
            metric_name TEXT    NOT NULL,
            metric_value REAL   NOT NULL,
            FOREIGN KEY(company_id) REFERENCES company(id)
        );
        """
    )

    # ------------------------------------------------------------
    # Populate reference / dictionary tables
    # ------------------------------------------------------------
    companies = [
        ("HFC", "HollyFrontier Corporation"),
        ("OC", "OtherCo Energy Inc."),
    ]
    cur.executemany("INSERT INTO company (ticker, name) VALUES (?, ?);", companies)

    # Map company ticker to generated ID for convenience
    cur.execute("SELECT id, ticker FROM company;")
    company_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Equity awards
    awards = [
        # Award we actually care about
        (
            company_id_map["HFC"],
            "Legacy Frontier Performance Share Units",  # award_name
            "Performance Share Units",                  # award_type
        ),
        # Distractions ---------------------------------------------------
        (
            company_id_map["HFC"],
            "Executive Stock Options 2011 Tranche",
            "Stock Options",
        ),
        (
            company_id_map["OC"],
            "OtherCo 2012 PSU Grant",
            "Performance Share Units",
        ),
    ]
    cur.executemany(
        """
        INSERT INTO equity_award (company_id, award_name, award_type)
        VALUES (?, ?, ?);
        """,
        awards,
    )

    # Map award name to id
    cur.execute("SELECT id, award_name FROM equity_award;")
    award_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Allocation components (dictionary)
    components = [
        ("Post-merger services",),
        ("Pre-merger services",),
        ("Market adjustment",),
        ("Liquidity discount",),
        ("Volatility premium",),
    ]
    cur.executemany(
        "INSERT INTO allocation_component (component_desc) VALUES (?);", components
    )
    cur.execute("SELECT id, component_desc FROM allocation_component;")
    component_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------
    # Insert valuations + allocations
    # ------------------------------------------------------------
    valuations = [
        # The KEY record we need (total value 8.6 mm @ 2011-07-01)
        (
            award_id_map["Legacy Frontier Performance Share Units"],
            "2011-07-01",
            "Monte Carlo",
            8.6,
        ),
        # Many more irrelevant valuations to add noise ------------------
        (
            award_id_map["Legacy Frontier Performance Share Units"],
            "2012-01-01",
            "Black-Scholes",
            5.2,
        ),
        (
            award_id_map["Executive Stock Options 2011 Tranche"],
            "2011-07-01",
            "Black-Scholes",
            12.4,
        ),
        (
            award_id_map["OtherCo 2012 PSU Grant"],
            "2012-03-15",
            "Monte Carlo",
            6.8,
        ),
    ]
    cur.executemany(
        """
        INSERT INTO valuation (award_id, valuation_date, valuation_method, total_fair_value_mm)
        VALUES (?, ?, ?, ?);
        """,
        valuations,
    )

    # Map valuation key (award_id,date) → id for allocation insertion
    cur.execute("SELECT id, award_id, valuation_date FROM valuation;")
    valuation_key_to_id = {(row[1], row[2]): row[0] for row in cur.fetchall()}

    # --- Allocation rows (focus + noise) -------------------------------
    alloc_rows = [
        # The ones we actually need (7.3 mm post-merger ; 1.3 mm pre-merger)
        (
            valuation_key_to_id[
                (
                    award_id_map["Legacy Frontier Performance Share Units"],
                    "2011-07-01",
                )
            ],
            component_id_map["Post-merger services"],
            7.3,
        ),
        (
            valuation_key_to_id[
                (
                    award_id_map["Legacy Frontier Performance Share Units"],
                    "2011-07-01",
                )
            ],
            component_id_map["Pre-merger services"],
            1.3,
        ),
        # Allocations for irrelevant valuations -------------------------
        (
            valuation_key_to_id[(award_id_map["Legacy Frontier Performance Share Units"], "2012-01-01")],
            component_id_map["Post-merger services"],
            2.0,
        ),
        (
            valuation_key_to_id[(award_id_map["Legacy Frontier Performance Share Units"], "2012-01-01")],
            component_id_map["Market adjustment"],
            3.2,
        ),
        (
            valuation_key_to_id[(award_id_map["Executive Stock Options 2011 Tranche"], "2011-07-01")],
            component_id_map["Volatility premium"],
            12.4,
        ),
        (
            valuation_key_to_id[(award_id_map["OtherCo 2012 PSU Grant"], "2012-03-15")],
            component_id_map["Post-merger services"],
            3.4,
        ),
        (
            valuation_key_to_id[(award_id_map["OtherCo 2012 PSU Grant"], "2012-03-15")],
            component_id_map["Liquidity discount"],
            3.4,
        ),
    ]
    cur.executemany(
        """
        INSERT INTO valuation_allocation (valuation_id, component_id, amount_mm)
        VALUES (?, ?, ?);
        """,
        alloc_rows,
    )

    # ------------------------------------------------------------
    # Populate irrelevant large tables (price history, financial metrics)
    # ------------------------------------------------------------
    random.seed(42)

    def random_price(start: float):
        p = start
        while True:
            # simple random walk
            p += random.uniform(-1.0, 1.0)
            yield max(1.0, round(p, 2))

    # Stock price history for 2 years for both companies
    for ticker, start_price in (("HFC", 30.0), ("OC", 45.0)):
        comp_id = company_id_map[ticker]
        gen = random_price(start_price)
        cur_date = date(2010, 1, 1)
        end_date = date(2012, 12, 31)
        price_rows = []
        while cur_date <= end_date:
            price_rows.append((comp_id, cur_date.isoformat(), next(gen)))
            cur_date += timedelta(days=1)
        cur.executemany(
            "INSERT INTO stock_price_history (company_id, price_date, close_price) VALUES (?, ?, ?);",
            price_rows,
        )

    # Financial metrics (quarterly)
    metric_names = ["EBITDA", "Net Debt", "Revenue", "CapEx"]
    for comp_ticker in ["HFC", "OC"]:
        comp_id = company_id_map[comp_ticker]
        for year in (2010, 2011, 2012):
            for quarter in (1, 2, 3, 4):
                base_date = date(year, 3 * quarter, 15)
                for metric in metric_names:
                    value = random.uniform(100, 500)
                    cur.execute(
                        "INSERT INTO financial_metric (company_id, metric_date, metric_name, metric_value) VALUES (?, ?, ?, ?);",
                        (
                            comp_id,
                            base_date.isoformat(),
                            metric,
                            round(value, 2),
                        ),
                    )

    # ------------------------------------------------------------
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the SQLite database file to be generated.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
