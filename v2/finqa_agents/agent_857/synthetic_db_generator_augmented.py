import argparse
import sqlite3
from pathlib import Path

"""
This augmented DB generator creates a richer, more granular schema than the
minimal one used in the first phase.  The data that is actually necessary to
solve the target task (North-American 2001 revenue) is still present, but it is
now buried within a multi-table structure and surrounded by many other (mostly
irrelevant) facts that can potentially distract an agentic model.

Schema (high-level):

1. regions               – master list of geographic regions
2. metrics               – master list of financial metrics (gross-margin, % etc.)
3. region_financials     – fact table keyed by (region_id, metric_id, year)
                           value is stored in *native* units (millions or %)
4. extra_noise_tables    – a couple of decoy tables (transactions, news) that
                           have no bearing on the final answer but increase the
                           search space

Important modelling choices:
• We DO NOT store the sought revenue for North-America 2001 directly.
  Instead, only gross-margin & margin-percent are present, forcing a multi-hop
  reasoning chain.
• For other region-year pairs we *do* store revenue, creating an attractive but
  ultimately useless shortcut that might mislead a less-than-careful agent.
"""

def create_augmented_database(db_path: str):
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing tables so the script is idempotent
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS region_financials;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS regions;
        DROP TABLE IF EXISTS fx_rates;
        DROP TABLE IF EXISTS news_headlines;
        """
    )

    # ------------------------------------------------------------------
    # Create dim tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE regions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            unit         TEXT NOT NULL,   -- e.g. "million_usd", "percent"
            description  TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Create fact table
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE region_financials (
            region_id   INTEGER,
            metric_id   INTEGER,
            year        INTEGER,
            value       REAL,
            PRIMARY KEY (region_id, metric_id, year),
            FOREIGN KEY (region_id) REFERENCES regions(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Some purely noisy / decoy tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fx_rates (
            currency TEXT PRIMARY KEY,
            usd_rate REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE news_headlines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT,
            headline TEXT,
            published DATE
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimensions
    # ------------------------------------------------------------------
    regions = [
        "north america",
        "south america",
        "caribbean",
        "europe/africa",
        "asia",
    ]
    cur.executemany("INSERT INTO regions(name) VALUES (?);", [(r,) for r in regions])

    metrics = [
        ("gross_margin_million", "million_usd", "Gross margin expressed in millions of USD"),
        ("margin_percent", "percent", "Gross margin expressed as a percentage of revenue"),
        ("revenue_million", "million_usd", "Total revenue expressed in millions of USD"),
        ("operating_income_million", "million_usd", "Operating income in millions of USD"),
    ]
    cur.executemany("INSERT INTO metrics(name, unit, description) VALUES (?,?,?);", metrics)

    # Helper look-ups for FK ids
    cur.execute("SELECT id, name FROM regions;")
    region_id_map = {name: rid for rid, name in cur.fetchall()}

    cur.execute("SELECT id, name FROM metrics;")
    metric_id_map = {name: mid for mid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert financial facts (mix of useful & decoy)
    # ------------------------------------------------------------------
    facts = []  # (region_id, metric_id, year, value)

    # --- 2001 DATA (critical) -------------------------------------------------
    facts.extend([
        #   region,           metric                    year   value
        (region_id_map["north america"], metric_id_map["gross_margin_million"], 2001, 912.0),
        (region_id_map["north america"], metric_id_map["margin_percent"],        2001, 25.0),
        # intentionally omit revenue_million for NA-2001 so it must be derived

        (region_id_map["south america"], metric_id_map["gross_margin_million"], 2001, 522.0),
        (region_id_map["south america"], metric_id_map["margin_percent"],        2001, 30.0),
        (region_id_map["south america"], metric_id_map["revenue_million"],       2001, round(522.0 / 0.30, 2)),

        (region_id_map["caribbean"],     metric_id_map["gross_margin_million"], 2001, 457.0),
        (region_id_map["caribbean"],     metric_id_map["margin_percent"],        2001, 25.0),
        (region_id_map["caribbean"],     metric_id_map["revenue_million"],       2001, round(457.0 / 0.25, 2)),

        (region_id_map["europe/africa"], metric_id_map["gross_margin_million"], 2001, 310.0),
        (region_id_map["europe/africa"], metric_id_map["margin_percent"],        2001, 22.0),
        (region_id_map["europe/africa"], metric_id_map["operating_income_million"], 2001, 120.0),  # decoy

        (region_id_map["asia"],          metric_id_map["gross_margin_million"], 2001, 101.0),
        (region_id_map["asia"],          metric_id_map["margin_percent"],        2001, 15.0),
        (region_id_map["asia"],          metric_id_map["revenue_million"],       2001, round(101.0 / 0.15, 2)),
    ])

    # --- 2000 DATA (partially decoy) -----------------------------------------
    facts.extend([
        (region_id_map["north america"], metric_id_map["gross_margin_million"], 2000, 844.0),
        (region_id_map["north america"], metric_id_map["margin_percent"],        2000, 25.0),
        # we *do* store revenue for 2000 to create a potential shortcut trap
        (region_id_map["north america"], metric_id_map["revenue_million"],       2000, round(844.0 / 0.25, 2)),
        (region_id_map["north america"], metric_id_map["operating_income_million"], 2000, 230.0),
    ])

    # Commit financial facts
    cur.executemany(
        """
        INSERT INTO region_financials(region_id, metric_id, year, value)
        VALUES (?,?,?,?);
        """,
        facts,
    )

    # ------------------------------------------------------------------
    # Additional noise – populate fx_rates & news_headlines -------------------
    # These are entirely irrelevant for the question but increase DB surface.
    cur.executemany(
        "INSERT INTO fx_rates(currency, usd_rate) VALUES (?,?);",
        [
            ("USD", 1.0),
            ("EUR", 1.1),
            ("JPY", 0.0093),
            ("COP", 0.00026),
        ],
    )

    news_rows = [
        ("north america", "Utility sector records mixed performance in 2001", "2002-03-15"),
        ("asia", "Rationing impacts energy distribution margins", "2002-01-20"),
        ("europe/africa", "Sonel reports continued losses", "2002-04-10"),
    ]
    cur.executemany(
        "INSERT INTO news_headlines(region, headline, published) VALUES (?,?,?);",
        news_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with decoy tables.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
