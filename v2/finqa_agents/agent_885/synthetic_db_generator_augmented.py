import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database generator intentionally builds a noticeably more
complex schema than the minimal one produced in the earlier step.  The goal is
still to keep the ground-truth answer discoverable, yet to lengthen the path an
agent has to follow and introduce distractors that may lure the agent into
wrong tool-usage chains.

Schema overview (all tables are created inside a single SQLite file):

1. intangible_asset_categories
   id INTEGER  PK
   display_name TEXT  – human-friendly asset class name (e.g. "purchased technology")
   category_code TEXT – short internal code (e.g. "PT")
   asset_family TEXT  – high-level bucket (e.g. "intangibles", "tangibles", "goodwill")

2. intangible_asset_metrics
   id INTEGER  PK
   category_id  INTEGER  FK → intangible_asset_categories(id)
   metric_name  TEXT      – e.g. "weighted_average_useful_life_years",
                            "impairment_indicator", "carrying_amount_musd" …
   metric_value REAL      – numeric value
   metric_unit  TEXT      – e.g. "years", "bool", "USDm"
   fiscal_year  INTEGER   – year the metric relates to

3. tangible_asset_depreciation  (DISTRACTOR table not required for the answer)
   id INTEGER PK
   asset_type TEXT
   dep_rate_pct REAL

The correct answer (16.7%) can be derived via:
   intangible_asset_categories   → obtain internal category_code "PT"
   intangible_asset_metrics      → fetch metric_value where metric_name =
                                   "weighted_average_useful_life_years" for that
                                   category_id (value=6)
   compute 100 / 6 = 16.7%

Extra unrelated rows/metrics are included to make reasoning trickier.
"""

INTANGIBLE_ASSET_ROWS = [
    # display_name                                 code   family        useful_life
    ("purchased technology",                       "PT",  "intangibles", 6),
    ("customer contracts and relationships",       "CCR", "intangibles", 9),
    ("trademarks",                                 "TM",  "intangibles", 9),
    ("acquired rights to use technology",          "ARUT","intangibles", 10),
    ("backlog",                                    "BL",  "intangibles", 2),
    ("other intangibles",                          "OI",  "intangibles", 4),
    # distractors belonging to other families
    ("goodwill",                                   "GW",  "goodwill",     None),
    ("property, plant and equipment",              "PPE", "tangibles",    None),
]


def build_database(db_path: str) -> None:
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table 1: intangible_asset_categories
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE intangible_asset_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            display_name TEXT NOT NULL,
            category_code TEXT NOT NULL UNIQUE,
            asset_family TEXT NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Table 2: intangible_asset_metrics
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE intangible_asset_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL,
            metric_unit TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            FOREIGN KEY(category_id) REFERENCES intangible_asset_categories(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Table 3: tangible_asset_depreciation  (pure distraction)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE tangible_asset_depreciation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_type TEXT NOT NULL,
            dep_rate_pct REAL NOT NULL
        );
        """
    )

    # -------------------------------
    # Populate category table first
    # -------------------------------
    for display_name, code, family, useful_life in INTANGIBLE_ASSET_ROWS:
        cur.execute(
            "INSERT INTO intangible_asset_categories (display_name, category_code, asset_family) VALUES (?,?,?);",
            (display_name, code, family),
        )

    # -------------------------------
    # Populate intangible_asset_metrics
    # -------------------------------
    # Retrieve mapping display_name → id
    cur.execute("SELECT id, display_name FROM intangible_asset_categories;")
    id_map = {row[1]: row[0] for row in cur.fetchall()}

    current_year = datetime.now().year
    random.seed(42)
    for display_name, code, family, useful_life in INTANGIBLE_ASSET_ROWS:
        cat_id = id_map[display_name]

        # metric 1: weighted_average_useful_life_years (only for rows where we have it)
        if useful_life is not None:
            cur.execute(
                """
                INSERT INTO intangible_asset_metrics
                (category_id, metric_name, metric_value, metric_unit, fiscal_year)
                VALUES (?,?,?,?,?);
                """,
                (cat_id, "weighted_average_useful_life_years", useful_life, "years", current_year),
            )

        # Add some filler/distractor metrics for *all* categories
        cur.execute(
            """
            INSERT INTO intangible_asset_metrics
            (category_id, metric_name, metric_value, metric_unit, fiscal_year)
            VALUES (?,?,?,?,?);
            """,
            (
                cat_id,
                "carrying_amount_musd",
                round(random.uniform(50, 2000), 2),
                "USDm",
                current_year,
            ),
        )
        cur.execute(
            """
            INSERT INTO intangible_asset_metrics
            (category_id, metric_name, metric_value, metric_unit, fiscal_year)
            VALUES (?,?,?,?,?);
            """,
            (
                cat_id,
                "impairment_indicator",
                random.choice([0, 0, 0, 1]),  # mostly 0s
                "bool",
                current_year,
            ),
        )

    # -------------------------------
    # Populate tangible_asset_depreciation (irrelevant)
    # -------------------------------
    ppe_assets = [
        ("machinery", 12.5),
        ("buildings", 3.3),
        ("vehicles", 20.0),
        ("office equipment", 25.0),
    ]
    cur.executemany(
        "INSERT INTO tangible_asset_depreciation (asset_type, dep_rate_pct) VALUES (?,?);",
        ppe_assets,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with distractors")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()
