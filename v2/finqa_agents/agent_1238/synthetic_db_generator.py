import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# ---------------------------------------------------------------------------
# This script builds the minimal SQLite schema required to answer the question:
#   "what is the value of current maturities of long-term debt as a percent of
#    total long-term debt for the first column?"
#
# The required calculation only needs two numeric facts from the scenario:
#   1. current maturities of long-term debt  (-1263.3)
#   2. total long-term debt 2013 KMP         ( 10282.8)
#
# For generality we put them, together with a few extra rows, into a single
# table called `debt_items`.
# ---------------------------------------------------------------------------

def build_db(path: str):
    con = sqlite3.connect(path)
    cur = con.cursor()

    # Drop table if it exists to ensure idempotency when the script is re-run
    cur.execute("DROP TABLE IF EXISTS debt_items")

    cur.execute(
        """
        CREATE TABLE debt_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT    NOT NULL,
            amount      REAL    NOT NULL  -- value from the first column (USD millions)
        )
        """
    )

    # Insert the minimal set of rows plus a couple of distractors
    rows = [
        ("kinder morgan liquids terminals llc ‑ n.j. dev revenue bonds due jan 15 2018", 25.0),
        ("kinder morgan operating l.p. jackson-union cos. il revenue bonds due apr 1 2024", 23.7),
        ("international marine terminals ‑ plaquemines la revenue bonds due mar 15 2025", 40.0),
        ("other miscellaneous subsidiary debt", 1.3),
        ("unamortized debt discount on long-term debt", -20.3),
        # Key rows needed for the answer
        ("current maturities of long-term debt", -1263.3),
        ("total long-term debt 2013 kmp", 10282.8),
    ]

    cur.executemany("INSERT INTO debt_items (description, amount) VALUES (?, ?)", rows)
    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
