import argparse
import sqlite3
from pathlib import Path

"""
This script builds a *minimal* synthetic SQLite database that is sufficient to
answer the question:

    For 2001 what was the net change in AOCI in millions?

Finance-wise, the net change in Accumulated Other Comprehensive Income (AOCI)
for a period is driven by those OCI items that **remain** in equity at the end
of the period.  In the excerpt given, only the "change in fair value" component
meets this criterion; the reclassification component is transferred out of
OCI and therefore does **not** affect the year-end AOCI balance.

We model this with two tables:

1. tax_rates(year INTEGER PRIMARY KEY, rate REAL)
   –  Allows tools to discover the blended statutory tax rate applicable to a
      given year.  A single 50 % rate is provided for 2001 because the initial
      solution assumed a 50 % effective rate.

2. oci_activities(
       year                INTEGER,
       activity            TEXT,
       amount_before_tax   INTEGER,   -- in millions
       amount_net_of_tax   INTEGER,   -- in millions
       remains_in_equity   INTEGER,   -- 1=True, 0=False
       PRIMARY KEY (year, activity)
   )
   –  Stores each line item from the OCI roll-forward disclosure that is
     relevant to the question.  For 2001 we include two rows:
       • a +4 million before-tax (net +2 million after-tax) change in fair value
         that remains in equity; and
       • a −32 million before-tax (−20 million after-tax) reclassification that
         does *not* remain in equity.

With these two tables an agent can:
   a) look up the tax rate if it wants to convert from before-tax to net-of-tax
      amounts; and
   b) filter the 2001 OCI activities where remains_in_equity == 1 and sum their
      net-of-tax amounts, yielding the correct answer of 2 (millions).
"""

def build_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --- Create schema ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_rates (
            year INTEGER PRIMARY KEY,
            rate REAL NOT NULL -- expressed as a decimal, e.g. 0.50 for 50 %
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS oci_activities (
            year               INTEGER NOT NULL,
            activity           TEXT    NOT NULL,
            amount_before_tax  INTEGER NOT NULL, -- millions
            amount_net_of_tax  INTEGER NOT NULL, -- millions
            remains_in_equity  INTEGER NOT NULL, -- 1=True, 0=False
            PRIMARY KEY (year, activity)
        );
        """
    )

    # --- Populate data ------------------------------------------------------
    # 1) blended statutory tax rate for 2001 assumed to be 50 % (0.50)
    cur.execute("INSERT OR REPLACE INTO tax_rates(year, rate) VALUES (?, ?);", (2001, 0.50))

    # 2) OCI line items for 2001 (amounts in millions)
    rows = [
        # activity, before-tax, net-of-tax, remains?
        (2001, "change in fair value",           4,   2, 1),
        (2001, "reclassification to earnings", -32, -20, 0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO oci_activities(year, activity, amount_before_tax, amount_net_of_tax, remains_in_equity) VALUES (?, ?, ?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)
    print(f"Synthetic finance DB created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()