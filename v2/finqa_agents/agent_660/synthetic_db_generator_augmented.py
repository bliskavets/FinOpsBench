import argparse
import sqlite3
from pathlib import Path
import random

"""
This *augmented* database generator intentionally makes the data model
more elaborate than in the minimal version so that an agent has to follow
additional hops (table joins) to obtain the very same pieces of information.

Schema overview (only the parts relevant to the task are documented – we also
insert a few distraction tables/rows that are **not** needed for the answer):

1.   dim_year
        year_id        INTEGER  PRIMARY KEY
        calendar_year  INTEGER  UNIQUE

     A conventional star-schema date dimension so that the actual facts do
     not store the literal year number.

2.   dim_company
        company_id  INTEGER  PRIMARY KEY
        ticker       TEXT     UNIQUE
        legal_name   TEXT

     Holds a handful of companies; the one we care about is Goldman Sachs
     (ticker = "GS").  Additional companies are inserted as noise.

3.   fact_share_repurchase
        repurchase_id   INTEGER  PRIMARY KEY
        company_id      INTEGER  REFERENCES dim_company(company_id)
        year_id         INTEGER  REFERENCES dim_year(year_id)
        shares_mm       REAL     -- number of shares repurchased (in millions)
        avg_cost_usd    REAL     -- average cost per share in USD
        total_cost_mm   REAL     -- total cost of the programme (in millions)

     One row per company *per year*.

4.   dim_metric & fact_fin_kpi
     A pair of *extra* tables with random KPIs entirely unrelated to the
     question – their sole purpose is to increase the DB size and to create
     potential distraction for sloppy agents.  These will not be used by the
     reference solution/tools.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _create_tables(cur):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_year (
            year_id        INTEGER PRIMARY KEY,
            calendar_year  INTEGER UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_company (
            company_id  INTEGER PRIMARY KEY,
            ticker       TEXT UNIQUE,
            legal_name   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_share_repurchase (
            repurchase_id INTEGER PRIMARY KEY,
            company_id    INTEGER REFERENCES dim_company(company_id),
            year_id       INTEGER REFERENCES dim_year(year_id),
            shares_mm     REAL,
            avg_cost_usd  REAL,
            total_cost_mm REAL
        );
        """
    )

    # Irrelevant, distraction tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_metric (
            metric_id   INTEGER PRIMARY KEY,
            metric_name TEXT UNIQUE
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_fin_kpi (
            kpi_id     INTEGER PRIMARY KEY,
            company_id INTEGER REFERENCES dim_company(company_id),
            year_id    INTEGER REFERENCES dim_year(year_id),
            metric_id  INTEGER REFERENCES dim_metric(metric_id),
            value      REAL
        );
        """
    )


def _populate_dimension_tables(cur):
    # Years 2012-2020 for noise – only 2014-2016 are relevant
    years = list(range(2012, 2021))
    cur.executemany(
        "INSERT OR IGNORE INTO dim_year(calendar_year) VALUES (?)",
        [(y,) for y in years],
    )

    # A few companies, Goldman Sachs has ticker GS and company_id will be fetched
    companies = [
        ("GS", "The Goldman Sachs Group, Inc."),
        ("JPM", "JPMorgan Chase & Co."),
        ("MS", "Morgan Stanley"),
        ("C", "Citigroup Inc."),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO dim_company(ticker, legal_name) VALUES (?,?)",
        companies,
    )

    # Some random metrics for distraction
    metrics = [
        ("Return on Equity",),
        ("Tier 1 Capital Ratio",),
        ("Net Interest Margin",),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO dim_metric(metric_name) VALUES (?)",
        metrics,
    )


def _populate_fact_share_repurchase(cur):
    # Helper to fetch surrogate keys
    cur.execute("SELECT company_id FROM dim_company WHERE ticker='GS'")
    gs_company_id = cur.fetchone()[0]

    cur.execute("SELECT year_id FROM dim_year WHERE calendar_year IN (2014,2015,2016)")
    year_key_map = {year: year_id for year_id, year in cur.execute("SELECT year_id, calendar_year FROM dim_year WHERE calendar_year BETWEEN 2012 AND 2020")}

    # True figures for Goldman Sachs that we actually need
    data_gs = [
        (gs_company_id, year_key_map[2016], 36.6, 165.88, 6069),
        (gs_company_id, year_key_map[2015], 22.1, 189.41, 4195),
        (gs_company_id, year_key_map[2014], 31.4, 171.79, 5469),
    ]

    # Insert data for other years for Goldman – random noise
    for yr in (2012, 2013, 2017, 2018, 2019, 2020):
        data_gs.append(
            (
                gs_company_id,
                year_key_map[yr],
                round(random.uniform(10, 60), 1),  # random share count
                round(random.uniform(120, 220), 2),
                round(random.uniform(2000, 8000), 0),
            )
        )

    # Insert data for other companies across multiple years – pure distraction
    cur.execute("SELECT company_id, ticker FROM dim_company WHERE ticker != 'GS'")
    other_companies = cur.fetchall()
    for company_id, _ in other_companies:
        for yr in range(2012, 2021):
            if random.random() < 0.5:
                continue  # sparse data
            cur.execute(
                "INSERT INTO fact_share_repurchase (company_id, year_id, shares_mm, avg_cost_usd, total_cost_mm) "
                "VALUES (?,?,?,?,?)",
                (
                    company_id,
                    year_key_map[yr],
                    round(random.uniform(5, 70), 1),
                    round(random.uniform(20, 300), 2),
                    round(random.uniform(500, 10000), 0),
                ),
            )

    # Finally insert the GS rows (make sure they overwrite random values if any)
    cur.executemany(
        "INSERT OR REPLACE INTO fact_share_repurchase (company_id, year_id, shares_mm, avg_cost_usd, total_cost_mm) "
        "VALUES (?,?,?,?,?)",
        data_gs,
    )


def _populate_fact_fin_kpi(cur):
    # Populate random KPIs as further distraction
    cur.execute("SELECT company_id FROM dim_company")
    company_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT year_id FROM dim_year")
    year_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT metric_id FROM dim_metric")
    metric_ids = [row[0] for row in cur.fetchall()]

    for company_id in company_ids:
        for year_id in year_ids:
            for metric_id in metric_ids:
                if random.random() < 0.2:  # not every combo, keep it sparse
                    value = round(random.uniform(0, 25), 2)
                    cur.execute(
                        "INSERT INTO fact_fin_kpi(company_id, year_id, metric_id, value) VALUES (?,?,?,?)",
                        (company_id, year_id, metric_id, value),
                    )


def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_tables(cur)

    # Truncate any existing data to make the script re-runnable
    for tbl in ("fact_fin_kpi", "fact_share_repurchase", "dim_metric", "dim_company", "dim_year"):
        cur.execute(f"DELETE FROM {tbl};")

    _populate_dimension_tables(cur)
    _populate_fact_share_repurchase(cur)
    _populate_fact_fin_kpi(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    create_augmented_db(Path(args.output))
