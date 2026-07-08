import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple
import random


###############################################################################
# Synthetic (augmented) database generator                                    #
#                                                                             #
# The augmented schema purposefully introduces several indirections so that   #
# answering even a seemingly-simple question (e.g. a ratio between two        #
# financial metrics) requires joining through multiple tables.                #
#                                                                             #
# Schema overview (PK columns are marked with *):                              #
#                                                                             #
#   companies*          id*,  name                                             #
#   years*              id*,  year                                             #
#   segments*           id*,  company_id → companies.id,  name                 #
#   metrics*            id*,  name                                             #
#   segment_financials* id*,  segment_id → segments.id,                        #
#                               year_id → years.id,                           #
#                               metric_id → metrics.id,                       #
#                               amount_millions                               #
#                                                                             #
# The data inserted below are *just enough* for answering the target question #
# while also adding a fair amount of irrelevant noise (extra companies, years,#
# segments, and metrics).                                                      #
###############################################################################


# ------------------------------- constants ----------------------------------
TARGET_COMPANY = "Entergy"
TARGET_SEGMENT = "Wholesale Commodities"  # a sub-business of Entergy
TARGET_YEAR = 2017

# Values from the original exercise (in millions)
NET_REVENUE_2017_EWC = 1469.0
NUCLEAR_FUEL_EXPENSES_2017_EWC = 108.0

# Irrelevant (distractor) values that look similar but must not be used
IRRELEVANT_YEARS = [2015, 2016, 2018, 2019]
OTHER_COMPANIES = [
    ("OtherCorp", ["Generation", "Retail", "Trading"]),
    ("MegaPower", ["North America", "Europe", "Asia"]),
]
ADDITIONAL_METRICS = [
    "operating income",
    "operating expenses",
    "gross margin",
    "capital expenditures",
]


# --------------------------- helper functions -------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables (drop first if they exist)."""

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS segment_financials;
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );

        CREATE TABLE years (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE segments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            name        TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        CREATE TABLE metrics (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );

        CREATE TABLE segment_financials (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id      INTEGER NOT NULL,
            year_id         INTEGER NOT NULL,
            metric_id       INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (year_id)    REFERENCES years(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        );
        """
    )


def _ensure_entities(
    cur: sqlite3.Cursor,
    table: str,
    column: str,
    values: List[str],
) -> List[int]:
    """Insert missing rows into *table* and return *ids* in same order."""

    ids: List[int] = []
    for val in values:
        cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (val,))
        row = cur.fetchone()
        if row is None:
            cur.execute(f"INSERT INTO {table} ({column}) VALUES (?)", (val,))
            ids.append(cur.lastrowid)
        else:
            ids.append(row[0])
    return ids


def _insert_financial(cur: sqlite3.Cursor, seg_id: int, yr_id: int, met_id: int, amount: float):
    cur.execute(
        """
        INSERT INTO segment_financials (segment_id, year_id, metric_id, amount_millions)
        VALUES (?, ?, ?, ?)""",
        (seg_id, yr_id, met_id, amount),
    )


# ----------------------- main generator logic -------------------------------

def create_augmented_database(db_path: str):
    # Guarantee path exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)

    # 1. Insert companies (target + distractors)
    company_names = [TARGET_COMPANY] + [c[0] for c in OTHER_COMPANIES]
    company_ids = _ensure_entities(cur, "companies", "name", company_names)
    company_lookup = dict(zip(company_names, company_ids))

    # 2. Insert years (target + irrelevant)
    year_values = [TARGET_YEAR] + IRRELEVANT_YEARS
    year_ids = _ensure_entities(cur, "years", "year", year_values)
    year_lookup = dict(zip(year_values, year_ids))

    # 3. Insert metrics (core + additional)
    metric_names = ["net revenue", "nuclear fuel expenses"] + ADDITIONAL_METRICS
    metric_ids = _ensure_entities(cur, "metrics", "name", metric_names)
    metric_lookup = dict(zip(metric_names, metric_ids))

    # 4. Insert segments for each company
    segment_lookup: dict[Tuple[str, str], int] = {}

    # Target company and its segments
    target_segments = [TARGET_SEGMENT, "Utility Operations", "Corporate"]
    for seg in target_segments:
        cur.execute(
            """INSERT INTO segments (company_id, name) VALUES (?, ?)""",
            (company_lookup[TARGET_COMPANY], seg),
        )
        segment_lookup[(TARGET_COMPANY, seg)] = cur.lastrowid

    # Distractor companies & segments
    for comp, segs in OTHER_COMPANIES:
        for seg in segs:
            cur.execute(
                "INSERT INTO segments (company_id, name) VALUES (?, ?)",
                (company_lookup[comp], seg),
            )
            segment_lookup[(comp, seg)] = cur.lastrowid

    # 5. Insert FINANCIAL DATA ------------------------------------------------
    # 5a. Correct rows needed for the answer
    _insert_financial(
        cur,
        segment_lookup[(TARGET_COMPANY, TARGET_SEGMENT)],
        year_lookup[TARGET_YEAR],
        metric_lookup["net revenue"],
        NET_REVENUE_2017_EWC,
    )
    _insert_financial(
        cur,
        segment_lookup[(TARGET_COMPANY, TARGET_SEGMENT)],
        year_lookup[TARGET_YEAR],
        metric_lookup["nuclear fuel expenses"],
        NUCLEAR_FUEL_EXPENSES_2017_EWC,
    )

    # 5b. Insert distractor rows (randomly generated)
    random.seed(42)

    for (comp, segs) in OTHER_COMPANIES + [(TARGET_COMPANY, target_segments)]:
        for seg in segs:
            for yr in year_values:
                if yr == TARGET_YEAR and comp == TARGET_COMPANY and seg == TARGET_SEGMENT:
                    # Skip rows already inserted
                    continue
                seg_id = segment_lookup[(comp, seg)]
                yr_id = year_lookup[yr]
                for met in metric_names:
                    # Skip so as not to overwrite duplicates
                    if cur.execute(
                        "SELECT 1 FROM segment_financials WHERE segment_id=? AND year_id=? AND metric_id=(SELECT id FROM metrics WHERE name=?)",
                        (seg_id, yr_id, met),
                    ).fetchone():
                        continue

                    # Generate a random but plausible number (0 – 3,000)
                    amount = round(random.uniform(0, 3000), 2)
                    met_id = metric_lookup[met]
                    _insert_financial(cur, seg_id, yr_id, met_id, amount)

    conn.commit()
    conn.close()


# --------------------------------- CLI --------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
