import argparse
import sqlite3
import os

# ---------------------------------------------------------------------------
# synthetic_db_generator.py
# ---------------------------------------------------------------------------
# This script creates a tiny SQLite database that contains the minimum amount
# of information required to answer the question:
#     "what percent of total revenues was represented by merchant services in 2006?"
#
# The database contains a single table – revenues – with one row per (year, segment).
# For realism and to keep the path to the solution open for future expansion, the
# table is populated for three fiscal years (2005-2007) and the ten revenue
# lines that appeared in the narrative.  Amounts are stored **in thousands** of
# dollars exactly as they were shown in the disclosure.
# ---------------------------------------------------------------------------

def create_database(db_path: str):
    # Ensure folder exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists so we can regenerate cleanly
    cur.execute("DROP TABLE IF EXISTS revenues")

    # Simple schema: one table with year, segment name, and amount in thousands
    cur.execute(
        """
        CREATE TABLE revenues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            segment TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        )
        """
    )

    # ------------------------------------------------------------------
    # Data taken from the 10-K excerpt in the scenario description
    # ------------------------------------------------------------------
    data = [
        # year 2007
        (2007, "domestic direct",               558026),
        (2007, "canada",                        224570),
        (2007, "asia-pacific",                   48449),
        (2007, "central and eastern europe",      51224),
        (2007, "domestic indirect and other",     46873),
        (2007, "merchant services",              929142),
        (2007, "domestic",                      115416),
        (2007, "europe",                          16965),
        (2007, "money transfer",                 132381),
        (2007, "total revenues",                1061523),

        # year 2006 (needed for the answer)
        (2006, "domestic direct",               481273),
        (2006, "canada",                        208126),
        (2006, "asia-pacific",                    2014),
        (2006, "central and eastern europe",      47114),
        (2006, "domestic indirect and other",     51987),
        (2006, "merchant services",              788500),
        (2006, "domestic",                      109067),
        (2006, "europe",                          10489),
        (2006, "money transfer",                 119556),
        (2006, "total revenues",                 908056),

        # year 2005
        (2005, "domestic direct",               410047),
        (2005, "canada",                        175190),
        (2005, "asia-pacific",                    2014),
        (2005, "central and eastern europe",      40598),
        (2005, "domestic indirect and other",     62033),
        (2005, "merchant services",              687868),
        (2005, "domestic",                       91448),
        (2005, "europe",                           5015),
        (2005, "money transfer",                  96463),
        (2005, "total revenues",                 784331),
    ]

    cur.executemany(
        "INSERT INTO revenues (fiscal_year, segment, amount_thousands) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
