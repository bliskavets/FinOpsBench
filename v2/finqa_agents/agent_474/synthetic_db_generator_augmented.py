import argparse
import sqlite3
from pathlib import Path
from datetime import date

"""Synthetic finance database – AUGMENTED version

The goal of this script is to create a substantially more complex schema than
in the minimal version so that answering even a *simple* cash-flow percentage
question requires several joins / reasoning hops.

Schema overview
===============
1. companies
   • id            INTEGER  PK
   • ticker        TEXT     UNIQUE  (e.g. "TCO")
   • name          TEXT

2. fiscal_years
   • id            INTEGER  PK
   • company_id    INTEGER  FK → companies.id
   • year          INTEGER          (e.g. 2017)
   • period_end    TEXT ISO-DATE    (e.g. "2017-12-31")

3. cash_flow_categories
   • id            INTEGER  PK
   • code          TEXT  UNIQUE  ("operating", "investing", "financing")
   • description   TEXT

4. cash_flow_values
   • id            INTEGER  PK
   • fiscal_year_id  INTEGER  FK → fiscal_years.id
   • category_id     INTEGER  FK → cash_flow_categories.id
   • amount_million  REAL         Signed number in *millions* USD

Data population strategy
------------------------
• Two companies are inserted:
      – TargetCo  (the one relevant for the answer)
      – DistractCo (noise)

• For TargetCo we load cash-flow numbers for FY-2015…2017 that match the
  scenario text so that the correct percentage (≈ 71.3 %) can still be
  derived.

• DistractCo gets random-looking numbers meant to mislead a poorly designed
  agent.

This set-up forces any solver to:
  1) pick the correct *company*;
  2) pick the correct *fiscal year* (2017 which ended on 2017-12-31);
  3) join through the category dimension to extract the two needed figures.
"""

###############################################################################
# Constants / synthetic seed data                                             #
###############################################################################

TARGET_COMPANY = {
    "ticker": "TCO",
    "name": "TargetCo, Inc."
}

DISTRACT_COMPANY = {
    "ticker": "DCO",
    "name": "DistractCo Ltd."
}

# The cash-flow numbers for *TargetCo* reproduce the scenario data
TARGET_CASH_FLOWS = {
    2017: {  # amounts in millions USD
        "operating":  22110,
        "investing": -15762,
        "financing":  -8475,
    },
    2016: {
        "operating":  21808,
        "investing": -25817,
        "financing":  -5739,
    },
    2015: {
        "operating":  19018,
        "investing":  -8183,
        "financing":   1912,
    },
}

# Random (irrelevant) data for the second company
DISTRACT_CASH_FLOWS = {
    2017: {
        "operating":  50000,
        "investing": -10000,
        "financing": -15000,
    },
    2016: {
        "operating":  47000,
        "investing": -12000,
        "financing": -10000,
    },
}

CATEGORIES = [
    ("operating",  "Net cash provided by operating activities"),
    ("investing",  "Net cash used for investing activities"),
    ("financing",  "Net cash provided by (used for) financing activities"),
]

###############################################################################
# Helper functions                                                            #
###############################################################################

def iso_end_of_year(year: int) -> str:
    """Return ISO-formatted date string for December-31 of *year*."""
    return date(year, 12, 31).isoformat()

###############################################################################
# Main builder                                                                #
###############################################################################

def build_database(path: Path) -> None:
    """Creates (or overwrites) the SQLite database at *path*."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        cur = conn.cursor()

        # Drop pre-existing tables to ensure idempotency
        cur.executescript(
            """
            DROP TABLE IF EXISTS cash_flow_values;
            DROP TABLE IF EXISTS cash_flow_categories;
            DROP TABLE IF EXISTS fiscal_years;
            DROP TABLE IF EXISTS companies;
            """
        )

        # ------------------------------------------------------------------
        # Create schema
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE companies (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker  TEXT    NOT NULL UNIQUE,
                name    TEXT    NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE fiscal_years (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id  INTEGER NOT NULL REFERENCES companies(id),
                year        INTEGER NOT NULL,
                period_end  TEXT    NOT NULL  -- ISO date string
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE cash_flow_categories (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                code        TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE cash_flow_values (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                fiscal_year_id  INTEGER NOT NULL REFERENCES fiscal_years(id),
                category_id     INTEGER NOT NULL REFERENCES cash_flow_categories(id),
                amount_million  REAL    NOT NULL
            );
            """
        )

        # ------------------------------------------------------------------
        # Populate static tables (categories & companies)
        # ------------------------------------------------------------------
        cur.executemany(
            "INSERT INTO cash_flow_categories (code, description) VALUES (?, ?)",
            CATEGORIES,
        )
        conn.commit()

        # Map category code → id for later fast look-up
        cur.execute("SELECT id, code FROM cash_flow_categories")
        cat_code_to_id = {code: cid for cid, code in cur.fetchall()}

        # Insert companies
        cur.execute(
            "INSERT INTO companies (ticker, name) VALUES (?, ?)",
            (TARGET_COMPANY["ticker"], TARGET_COMPANY["name"]),
        )
        target_company_id = cur.lastrowid

        cur.execute(
            "INSERT INTO companies (ticker, name) VALUES (?, ?)",
            (DISTRACT_COMPANY["ticker"], DISTRACT_COMPANY["name"]),
        )
        distract_company_id = cur.lastrowid
        conn.commit()

        # ------------------------------------------------------------------
        # Helper to insert a hierarchy of cash-flow numbers
        # ------------------------------------------------------------------
        def insert_company_flows(company_id: int, yearly_dict: dict[int, dict[str, float]]):
            for yr, flows in yearly_dict.items():
                cur.execute(
                    "INSERT INTO fiscal_years (company_id, year, period_end) VALUES (?, ?, ?)",
                    (company_id, yr, iso_end_of_year(yr)),
                )
                fy_id = cur.lastrowid

                for cat_code, amount in flows.items():
                    cur.execute(
                        "INSERT INTO cash_flow_values (fiscal_year_id, category_id, amount_million) VALUES (?, ?, ?)",
                        (fy_id, cat_code_to_id[cat_code], amount),
                    )

        # Insert data for both companies
        insert_company_flows(target_company_id, TARGET_CASH_FLOWS)
        insert_company_flows(distract_company_id, DISTRACT_CASH_FLOWS)

        conn.commit()

###############################################################################
# CLI wrapper                                                                 #
###############################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))
