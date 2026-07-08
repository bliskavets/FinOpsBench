import argparse
import random
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an *augmented* SQLite database that contains the information
required to answer the question about American Tower’s federal NOL
(expiring 2009-2013) **plus** a significant amount of extra structure and
rows whose only purpose is to increase the search space for the agent.

Schema overview
===============
1. period_ranges
   period_id   INTEGER  PK
   label       TEXT     unique human-readable identifier (e.g. “2009 to 2013”)
   start_year  INTEGER
   end_year    INTEGER
   in_scope    INTEGER  1 if the period is part of the company’s 20-year
                        carry-forward window (2004-2023), 0 otherwise

2. nol_values
   nol_id      INTEGER  PK
   period_id   INTEGER  FK → period_ranges(period_id)
   jurisdiction TEXT    (‘federal’, ‘state’, ‘international’, ...)
   amount_thousands INTEGER

3. jurisdiction_info         (distractor table)
   jurisdiction TEXT PK
   description  TEXT

4. tax_policy_changes        (distractor table)
   change_id    INTEGER PK
   eff_date     TEXT  ISO-8601
   jurisdiction TEXT
   narrative    TEXT

Only the first two tables are strictly needed for the answer; the last two
add plausible finance-domain noise so that the environment is harder to
navigate.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK support just to be safe.
    cur.execute("PRAGMA foreign_keys = ON")

    # -------------------- Create tables --------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS period_ranges (
            period_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT UNIQUE NOT NULL,
            start_year  INTEGER NOT NULL,
            end_year    INTEGER NOT NULL,
            in_scope    INTEGER NOT NULL CHECK (in_scope IN (0,1))
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nol_values (
            nol_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id   INTEGER NOT NULL,
            jurisdiction TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (period_id) REFERENCES period_ranges(period_id)
        )
        """
    )

    # Two purely distractor tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS jurisdiction_info (
            jurisdiction TEXT PRIMARY KEY,
            description  TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_policy_changes (
            change_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            eff_date     TEXT NOT NULL,
            jurisdiction TEXT NOT NULL,
            narrative    TEXT
        )
        """
    )

    # -------------------- Insert period_ranges --------------------
    period_rows = [
        ("1999 to 2003", 1999, 2003, 0),     # out-of-scope historic data
        ("2004 to 2008", 2004, 2008, 1),
        ("2009 to 2013", 2009, 2013, 1),
        ("2014 to 2018", 2014, 2018, 1),
        ("2019 to 2023", 2019, 2023, 1),
        ("2024 to 2028", 2024, 2028, 0),     # future projection – distractor
        ("aggregate total", 2004, 2023, 1),  # explicit total row
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO period_ranges (label, start_year, end_year, in_scope) VALUES (?,?,?,?)",
        period_rows,
    )

    # Fetch the just-created period_id for later FK inserts
    cur.execute("SELECT period_id, label FROM period_ranges")
    period_id_map = {label: pid for pid, label in cur.fetchall()}

    # -------------------- Insert nol_values --------------------
    # Real data for the in-scope periods (amounts are in thousands)
    nol_data_scoped = {
        "2004 to 2008": {"federal": 1451, "state": 483578},
        "2009 to 2013": {"federal": 12234, "state": 66666},
        "2014 to 2018": {"federal": 10191, "state": 235589},
        "2019 to 2023": {"federal": 903010, "state": 728139},
    }

    # Insert the scoped rows first
    nol_value_rows = []
    for label, amounts in nol_data_scoped.items():
        pid = period_id_map[label]
        for jurisdiction, amt in amounts.items():
            nol_value_rows.append((pid, jurisdiction, amt))

    # Add the explicit total row (helpful but not strictly necessary)
    total_pid = period_id_map["aggregate total"]
    nol_value_rows.extend(
        [
            (total_pid, "federal", 926886),
            (total_pid, "state", 1513972),
        ]
    )

    # Insert a few *irrelevant* jurisdictions & periods to serve as noise
    random_distractor_periods = ["1999 to 2003", "2024 to 2028"]
    for label in random_distractor_periods:
        pid = period_id_map[label]
        for jurisdiction in ["federal", "state", "international"]:
            # Fabricate some arbitrary numbers – THEY DO NOT AFFECT THE ANSWER
            nol_value_rows.append((pid, jurisdiction, random.randint(10_000, 500_000)))

    cur.executemany(
        "INSERT INTO nol_values (period_id, jurisdiction, amount_thousands) VALUES (?,?,?)",
        nol_value_rows,
    )

    # -------------------- Insert distractor table content --------------------
    cur.executemany(
        "INSERT OR IGNORE INTO jurisdiction_info (jurisdiction, description) VALUES (?,?)",
        [
            ("federal", "United States Federal Income Tax Jurisdiction"),
            ("state", "Combined U.S. State Income Tax Jurisdictions"),
            ("international", "Various non-U.S. jurisdictions"),
        ],
    )

    # Generate a handful of random tax-policy changes for noise.
    sample_narratives = [
        "Reduction in corporate tax rate",
        "Depreciation schedule modification",
        "Limitation on NOL carry-backs",
        "Introduction of minimum tax on book income",
    ]
    tax_change_rows = []
    for _ in range(12):
        tax_change_rows.append(
            (
                date.today().isoformat(),
                random.choice(["federal", "state", "international"]),
                random.choice(sample_narratives),
            )
        )
    cur.executemany(
        "INSERT INTO tax_policy_changes (eff_date, jurisdiction, narrative) VALUES (?,?,?)",
        tax_change_rows,
    )

    # Commit and close.
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target sqlite file to create/overwrite.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
