import argparse
import random
import sqlite3
from pathlib import Path

"""
This augmented generator enlarges the tiny schema that was sufficient for the
minimal environment.  The goal is to add misleading data _and_ to split the
critical figures over several tables so that the correct information is still
present but hidden in a noisier context.

Logical model
-------------
1.  capital_components
        year            – fiscal year of the disclosure
        approach        – regulatory framework (e.g. Basel III)
        component       – textual name of the item
        amount_mn       – signed integer, millions of USD
        is_tier1        – 1 if the component feeds Tier-1 Common equity,
                          0 otherwise (noise / different capital category)

2.  ratios
        year            – fiscal year
        approach        – Basel3_Standardised / Basel3_Advanced / …
        ratio_type      – Tier1Common / TotalCapital / LR …
        value_pct       – numeric ratio in percent

3.  regulatory_standards
        standard_name   – short identifier (unique)
        ratio_type      – Tier1Common / CET1 / …
        min_ratio_pct   – floor required to be "well-capitalised"

4.  risk_weighted_assets        (NOT needed for the answer but realistic)
        year            – fiscal year
        approach        – Advanced / Standardised …
        rwa_mn          – millions

All non-essential values are populated with pseudo-random numbers so that they
look plausible but play no role in the correct solution path.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_components(
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            approach        TEXT    NOT NULL,
            component       TEXT    NOT NULL,
            amount_mn       INTEGER NOT NULL,
            is_tier1        INTEGER NOT NULL DEFAULT 0,
            UNIQUE(year, approach, component)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ratios(
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            approach        TEXT    NOT NULL,
            ratio_type      TEXT    NOT NULL,
            value_pct       REAL    NOT NULL,
            UNIQUE(year, approach, ratio_type)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regulatory_standards(
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            standard_name   TEXT UNIQUE NOT NULL,
            ratio_type      TEXT NOT NULL,
            min_ratio_pct   REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS risk_weighted_assets(
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            approach        TEXT NOT NULL,
            rwa_mn          INTEGER NOT NULL,
            UNIQUE(year, approach)
        );
        """
    )

    conn.commit()


def _noise_amount():
    """Return a pseudo-random amount (millions) for non-relevant components."""
    return random.randint(5_000, 20_000)


def populate_db(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Capital components – real Tier-1 Common building blocks for 2013
    # ------------------------------------------------------------------
    real_rows = [
        (2013, "Basel III", "Tier1Common_Basel1",               148_887, 1),
        (2013, "Basel III", "AOCI_Adjustment",                     1_474, 1),
        (2013, "Basel III", "Addback_Basel1_Deductions",           1_780, 1),
        (2013, "Basel III", "Deferred_Tax_Asset_Deduction",          -741, 1),
        (2013, "Basel III", "Other_Adjustments",                     -198, 1),
        # The pre-computed Basel III Tier1 Common equity itself (convenience)
        (2013, "Basel III", "Tier1Common_Basel3_Total",           151_202, 1),
    ]

    # ------------------------------------------------------------------
    # 2) Add noise – other capital items that must *not* be included when
    #    the agent computes Tier-1 Common equity.
    # ------------------------------------------------------------------
    noise_components = [
        "Goodwill_Intangibles_Deduction",
        "Preferred_Stock",
        "Tier2_Subordinated_Debt",
        "Expected_Credit_Loss_Reserve",
        "Minority_Interest_T2",
    ]

    for comp in noise_components:
        real_rows.append((2013, "Basel III", comp, -_noise_amount(), 0))

    # Add another year (2012) to further distract the agent
    for comp in noise_components + ["Tier1Common_Basel3_Total"]:
        real_rows.append((2012, "Basel III", comp, _noise_amount(), 0))

    cur.executemany(
        """
        INSERT OR IGNORE INTO capital_components
        (year, approach, component, amount_mn, is_tier1)
        VALUES (?, ?, ?, ?, ?);
        """,
        real_rows,
    )

    # ------------------------------------------------------------------
    # Ratios table – include several approaches and years
    # ------------------------------------------------------------------
    ratio_rows = [
        (2013, "Basel3_Standardised", "Tier1Common", 9.4),
        (2013, "Basel3_Advanced",     "Tier1Common", 9.5),
        (2012, "Basel3_Standardised", "Tier1Common", 9.1),
        (2013, "Basel3_Standardised", "TotalCapital", 14.2),  # noise
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO ratios (year, approach, ratio_type, value_pct)
        VALUES (?, ?, ?, ?);
        """,
        ratio_rows,
    )

    # ------------------------------------------------------------------
    # Regulatory standards – only one is relevant, others serve as decoys
    # ------------------------------------------------------------------
    standard_rows = [
        ("BaselIII_min_well_capitalized", "Tier1Common", 6.5),
        ("BaselIII_min_leverage_ratio",   "Leverage",    4.0),  # decoy
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO regulatory_standards
        (standard_name, ratio_type, min_ratio_pct)
        VALUES (?, ?, ?);
        """,
        standard_rows,
    )

    # ------------------------------------------------------------------
    # Risk-weighted assets – purely ornamental for 2013 and 2012
    # ------------------------------------------------------------------
    rwa_rows = [
        (2013, "Basel3_Advanced", 1_590_873),
        (2012, "Basel3_Advanced", 1_420_337),
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO risk_weighted_assets
        (year, approach, rwa_mn) VALUES (?,?,?);
        """,
        rwa_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database for the Basel III capital question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite database
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_db(conn)


if __name__ == "__main__":
    main()
