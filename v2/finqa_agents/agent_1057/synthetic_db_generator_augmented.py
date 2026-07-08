import argparse
import sqlite3
from datetime import date, timedelta
import random

# ---------------------------------------------------------------------------
# Helper constants with deterministic splits so the result is reproducible.
# ---------------------------------------------------------------------------

AS_OF_TARGET = "2016-04-02"

# Country-level door counts that aggregate to the published geography totals
COUNTRY_DOORS_2016 = {
    # Americas subtotal 7,741
    "United States": 5000,
    "Canada": 1000,
    "Mexico": 800,
    "Brazil": 600,
    "Argentina": 341,

    # Europe subtotal 5,625
    "Italy": 700,
    "France": 800,
    "Germany": 900,
    "Spain": 600,
    "United Kingdom": 1000,
    "Sweden": 325,
    "Netherlands": 200,
    "Poland": 400,
    "Switzerland": 700,

    # Asia-Pacific subtotal 136 (Australia + NZ only in disclosure)
    "Australia": 80,
    "New Zealand": 56,
}

# Mapping from country to continent/geo group in line with the footnotes
COUNTRY_CONTINENT = {
    # Americas
    "United States": "Americas",
    "Canada": "Americas",
    "Mexico": "Americas",
    "Brazil": "Americas",
    "Argentina": "Americas",

    # Europe includes the Middle East per disclosure – we only list EU countries here
    "Italy": "Europe",
    "France": "Europe",
    "Germany": "Europe",
    "Spain": "Europe",
    "United Kingdom": "Europe",
    "Sweden": "Europe",
    "Netherlands": "Europe",
    "Poland": "Europe",
    "Switzerland": "Europe",

    # Asia (includes Australia/NZ in the company’s groupings)
    "Australia": "Asia",
    "New Zealand": "Asia",
}

# We will add a handful of distractor countries/continents that are NOT
# included in the wholesale disclosure to increase complexity.
DISTRACTOR_COUNTRIES = {
    "South Africa": ("Africa", 250),
    "China": ("Asia", 1200),
    "Japan": ("Asia", 950),
    "Russia": ("Europe", 500),
}

# ---------------------------------------------------------------------------
# Database creation logic.
# ---------------------------------------------------------------------------

def create_augmented_finance_db(db_path: str):
    """Create a richer database schema than the minimal version.

    Schema overview
    ---------------
    1. geography (geography_id INTEGER PRIMARY KEY, country TEXT, continent TEXT)
    2. wholesale_metrics (
           metric_id INTEGER PRIMARY KEY,
           geography_id INTEGER NOT NULL,
           metric TEXT NOT NULL,   -- e.g. "doors", "shop_within_shops"
           value INTEGER NOT NULL,
           as_of DATE NOT NULL,
           FOREIGN KEY (geography_id) REFERENCES geography(geography_id)
       )

    Only the *doors* metric is needed to solve the target question, but we also
    inject other metrics and older dates to mislead naïve agents.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS wholesale_metrics;
        DROP TABLE IF EXISTS geography;
        """
    )

    # Create fresh tables
    cur.execute(
        """
        CREATE TABLE geography (
            geography_id INTEGER PRIMARY KEY AUTOINCREMENT,
            country TEXT NOT NULL UNIQUE,
            continent TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE wholesale_metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            geography_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value INTEGER NOT NULL,
            as_of DATE NOT NULL,
            FOREIGN KEY (geography_id) REFERENCES geography(geography_id)
        );
        """
    )

    # Insert countries (both relevant and distractors)
    all_countries = set(COUNTRY_DOORS_2016.keys()).union(DISTRACTOR_COUNTRIES.keys())
    for country in sorted(all_countries):
        continent = COUNTRY_CONTINENT.get(country) or DISTRACTOR_COUNTRIES[country][0]
        cur.execute(
            "INSERT INTO geography (country, continent) VALUES (?, ?);",
            (country, continent),
        )

    # Helper to fetch geography_id
    def gid(country_name: str) -> int:
        cur.execute("SELECT geography_id FROM geography WHERE country = ?;", (country_name,))
        row = cur.fetchone()
        assert row, f"Country {country_name} was not inserted properly"
        return row[0]

    # Insert 2016 doors metric rows (true data for question)
    for country, doors in COUNTRY_DOORS_2016.items():
        cur.execute(
            """
            INSERT INTO wholesale_metrics (geography_id, metric, value, as_of)
            VALUES (?, 'doors', ?, ?);
            """,
            (gid(country), doors, AS_OF_TARGET),
        )

    # Insert the distractor countries for the same date (not part of official disclosure)
    for country, (_continent, doors) in DISTRACTOR_COUNTRIES.items():
        cur.execute(
            "INSERT INTO wholesale_metrics (geography_id, metric, value, as_of) VALUES (?, 'doors', ?, ?);",
            (gid(country), doors, AS_OF_TARGET),
        )

    # Insert OTHER METRICS to clutter the DB
    random.seed(42)
    for country in all_countries:
        # Two random extra metrics for 2016
        for metric in ("shop_within_shops", "sales_usd_millions"):
            value = random.randint(10, 5000)
            cur.execute(
                "INSERT INTO wholesale_metrics (geography_id, metric, value, as_of) VALUES (?, ?, ?, ?);",
                (gid(country), metric, value, AS_OF_TARGET),
            )

        # Historical doors metric for 2015 (different as_of date) – potential distraction
        doors_2015 = int(random.uniform(0.8, 0.95) * (
            COUNTRY_DOORS_2016.get(country) or DISTRACTOR_COUNTRIES[country][1]
        ))
        cur.execute(
            "INSERT INTO wholesale_metrics (geography_id, metric, value, as_of) VALUES (?, 'doors', ?, '2015-03-28');",
            (gid(country), doors_2015),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point so the script can be invoked directly by the evaluation
# harness.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_augmented_finance_db(args.output)


if __name__ == "__main__":
    main()
