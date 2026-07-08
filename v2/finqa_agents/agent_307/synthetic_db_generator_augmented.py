import argparse
import sqlite3
from datetime import date

"""
This *augmented* database generator intentionally introduces a richer schema
with multiple interconnected tables and plenty of extra (distracting) data so
that an autonomous agent is required to do multi-hop reasoning to obtain the
figures it needs.  Nevertheless, the ground-truth numbers that lead to the
final answer (USD 5,300 k for 110 common shares issued in the AEG deal) are
still fully recoverable.

Schema Overview
---------------
1) acquisitions
   id (PK) | name | announce_date | target_country | industry

2) consideration_components
   id (PK) | acquisition_id (FK) | component_type       -- e.g. "cash", "shares", "debt"
            | amount_thousands | currency | description
   *This captures all forms of consideration except equity that is broken out
    in more detail inside `share_issuances`.*

3) share_issuances
   id (PK) | acquisition_id (FK) | share_class | shares_issued | fair_value_thousands | currency
   *Contains the key figures that the agent ultimately needs.*

4) fx_rates
   id (PK) | currency | usd_rate | as_of_date
   *Simple FX table that could be used by tools to convert non-USD amounts.*

We also seed a handful of unrelated transactions meant to act as red herrings.
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _exec(cur: sqlite3.Cursor, sql: str, params: tuple = ()):  # noqa: D401 (one-liner helper)
    """Convenience wrapper that auto-commits after each statement."""
    cur.execute(sql, params)


# ---------------------------------------------------------------------------
# Main builder
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing objects so the script is idempotent.
    for tbl in [
        "fx_rates",
        "share_issuances",
        "consideration_components",
        "acquisitions",
    ]:
        _exec(cur, f"DROP TABLE IF EXISTS {tbl};")

    # 1) acquisitions -----------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE acquisitions (
            id              INTEGER PRIMARY KEY,
            name            TEXT NOT NULL,
            announce_date   TEXT NOT NULL,   -- ISO date string
            target_country  TEXT,
            industry        TEXT
        );
        """,
    )

    acquisitions = [
        (1, "AEG Acquisition", "2006-05-02", "Germany", "Medical Devices"),
        (2, "Cytyc Corporation Merger", "2007-10-22", "USA", "Diagnostics"),
        (3, "GenProbe Takeover", "2009-02-11", "USA", "Biotech"),
    ]
    cur.executemany(
        "INSERT INTO acquisitions VALUES (?,?,?,?,?);",
        acquisitions,
    )

    # 2) consideration_components -------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE consideration_components (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            component_type TEXT NOT NULL,        -- cash / shares / debt etc.
            amount_thousands REAL NOT NULL,
            currency TEXT NOT NULL,
            description TEXT,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """,
    )

    consideration_data = [
        # AEG deal components (cash portion + fees)
        (1, 1, "cash", 24_100, "EUR", "Cash consideration paid in EUR thousands"),
        (2, 1, "fees", 1_900, "USD", "Acquisition related fees and expenses"),
        # Cytyc deal – entirely distracting data
        (3, 2, "cash", 5_800_000, "USD", "Large cash offer"),
        (4, 2, "debt", 300_000, "USD", "Debt assumption"),
    ]
    cur.executemany(
        "INSERT INTO consideration_components VALUES (?,?,?,?,?,?);",
        consideration_data,
    )

    # 3) share_issuances ---------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE share_issuances (
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            share_class TEXT NOT NULL,
            shares_issued INTEGER NOT NULL,
            fair_value_thousands REAL NOT NULL,
            currency TEXT NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """,
    )

    share_issuances = [
        # The row relevant to the task
        (1, 1, "Hologic common", 110, 5_300.0, "USD"),
        # Additional noise rows
        (2, 2, "Hologic common", 95_000, 5_700_000.0, "USD"),
        (3, 3, "Hologic preferred", 10_000, 1_250_000.0, "USD"),
    ]
    cur.executemany(
        "INSERT INTO share_issuances VALUES (?,?,?,?,?,?);",
        share_issuances,
    )

    # 4) fx_rates ----------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE fx_rates (
            id INTEGER PRIMARY KEY,
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL,   -- How many USD for 1 unit of the currency
            as_of_date TEXT NOT NULL
        );
        """,
    )

    today = date.today().isoformat()
    fx_rows = [
        (1, "EUR", 1.10, today),
        (2, "GBP", 1.26, today),
        (3, "JPY", 0.0091, today),
    ]
    cur.executemany("INSERT INTO fx_rates VALUES (?,?,?,?);", fx_rows)

    # Commit & close -------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database for the Hologic AEG task.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
