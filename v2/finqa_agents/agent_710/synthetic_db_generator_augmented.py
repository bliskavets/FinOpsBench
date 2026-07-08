import argparse
import sqlite3
from pathlib import Path
import random

"""
Augmented synthetic DB generator for the BlackRock non-operating income scenario.

The goal of this *augmented* version is to create a louder, more realistic
financial dataset that still contains all the information required to compute the
2013 ratio – but now scattered across multiple related tables and mixed with
irrelevant (distractor) data.

Schema (all monetary fields are stored in *millions of USD*):

1. years
   ───────────────────────────────────────────────────────────────
   year INTEGER PRIMARY KEY,
   description TEXT                         -- free form blurb

2. gaap_nonoperating_income                -- GAAP numbers per year
   ───────────────────────────────────────────────────────────────
   year INTEGER PRIMARY KEY REFERENCES years(year),
   value REAL                               -- can be +/-

3. nci_impacts                              -- net income (loss) attributable to NCI
   ───────────────────────────────────────────────────────────────
   year INTEGER REFERENCES years(year),
   impact_name TEXT,                        -- e.g. "ordinary_share", "special_units"
   value REAL,
   PRIMARY KEY (year, impact_name)

4. nonoperating_adjustments                 -- the individual adjustments that
                                             -- lead to the *as-adjusted* figure
   ───────────────────────────────────────────────────────────────
   year INTEGER REFERENCES years(year),
   adj_name TEXT,                           -- descriptive label
   value REAL,                              -- signed
   category TEXT DEFAULT 'nonrecurring',
   PRIMARY KEY (year, adj_name)

5. noisy_financials                         -- completely irrelevant extra data
   ───────────────────────────────────────────────────────────────
   id INTEGER PRIMARY KEY AUTOINCREMENT,
   year INTEGER,
   metric TEXT,
   value REAL

With this design, the agent (via tools) will have to:
  • read the GAAP value from table 2,
  • subtract the *sum* of NCI impacts from table 3 for the year,
  • add the *sum* of adjustments from table 4 for the same year,
    to reconstruct the «non-operating income (expense) less NCI, as adjusted».

That figure is then divided by the GAAP value to obtain the requested percentage.
"""

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

IRRELEVANT_METRICS = [
    "operating_margin", "assets_under_management", "net_interest_income",
    "fee_revenue", "provision_for_credit_losses", "marketing_expense",
]

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS years(
            year        INTEGER PRIMARY KEY,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS gaap_nonoperating_income(
            year   INTEGER PRIMARY KEY REFERENCES years(year),
            value  REAL
        );

        CREATE TABLE IF NOT EXISTS nci_impacts(
            year         INTEGER REFERENCES years(year),
            impact_name  TEXT,
            value        REAL,
            PRIMARY KEY (year, impact_name)
        );

        CREATE TABLE IF NOT EXISTS nonoperating_adjustments(
            year      INTEGER REFERENCES years(year),
            adj_name  TEXT,
            value     REAL,
            category  TEXT DEFAULT 'nonrecurring',
            PRIMARY KEY (year, adj_name)
        );

        CREATE TABLE IF NOT EXISTS noisy_financials(
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER,
            metric TEXT,
            value  REAL
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Core data needed to answer the question
# ---------------------------------------------------------------------------

NEEDED_DATA = {
    2013: {
        "gaap": 116,
        "nci_impacts": {
            "ordinary_share": 19,
        },
        "adjustments": {
            "charitable_contribution": -80,
            "deferred_comp_compensation": -10,
        },
    },
    2012: {
        "gaap": -54,
        "nci_impacts": {
            "ordinary_share": -18,
        },
        "adjustments": {
            "charitable_contribution": 0,   # excluded for realism
            "deferred_comp_compensation": -6,
        },
    },
    2011: {
        "gaap": -114,
        "nci_impacts": {
            "ordinary_share": 2,
        },
        "adjustments": {
            "charitable_contribution": 0,
            "deferred_comp_compensation": 3,
        },
    },
}

# ---------------------------------------------------------------------------
# Noise generators (irrelevant data)
# ---------------------------------------------------------------------------

def populate_noise(conn: sqlite3.Connection, years):
    """Insert random irrelevant financial rows to distract the agent."""
    rows = []
    rng = random.Random(42)
    for yr in years:
        for metric in IRRELEVANT_METRICS:
            # Produce a semi-consistent but randomish number
            base = rng.uniform(-200, 200)
            variation = rng.uniform(-20, 20)
            rows.append((yr, metric, round(base + variation, 2)))
    conn.executemany(
        "INSERT INTO noisy_financials(year, metric, value) VALUES (?,?,?)",
        rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main population routine
# ---------------------------------------------------------------------------

def populate_required_data(conn: sqlite3.Connection):
    # years table
    for yr in NEEDED_DATA:
        conn.execute(
            "INSERT OR REPLACE INTO years(year, description) VALUES (?,?)",
            (yr, f"Fiscal year {yr}"),
        )

    # gaap table
    for yr, data in NEEDED_DATA.items():
        conn.execute(
            "INSERT OR REPLACE INTO gaap_nonoperating_income(year, value) VALUES (?,?)",
            (yr, data["gaap"]),
        )

    # nci impacts
    for yr, data in NEEDED_DATA.items():
        for name, val in data["nci_impacts"].items():
            conn.execute(
                "INSERT OR REPLACE INTO nci_impacts(year, impact_name, value) VALUES (?,?,?)",
                (yr, name, val),
            )

    # adjustments
    for yr, data in NEEDED_DATA.items():
        for name, val in data["adjustments"].items():
            conn.execute(
                "INSERT OR REPLACE INTO nonoperating_adjustments(year, adj_name, value) VALUES (?,?,?)",
                (yr, name, val),
            )

    conn.commit()

# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB for testing agents.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # fresh build each time

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_required_data(conn)
        populate_noise(conn, years=list(NEEDED_DATA.keys()))
    finally:
        conn.close()

if __name__ == "__main__":
    main()
