import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic database generator for the “future minimum lease payments” table
# ---------------------------------------------------------------------------
# We only model the data strictly necessary to answer the question:
#   “In 2016 what was the percent of the total operating leases that was due 
#    (including terms greater than 12 months)”
# The required numbers are:
#   – Operating-lease amount due the next year (2017): 461
#   – Total future minimum operating-lease payments: 3043
# The answer is 461 / 3043 ≈ 15 %.
#
# Database schema
# ---------------
# Table: lease_payments
#   id             INTEGER  PRIMARY KEY
#   reporting_year INTEGER   -- the year the disclosure is made (we only need 2016 here)
#   payment_year   TEXT      -- “2017”, “2018”, …, “Later Years”, “Total” …
#   lease_type     TEXT      -- “operating” or “capital”
#   amount         REAL      -- positive or negative number, in millions USD
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporting_year INTEGER NOT NULL,
            payment_year TEXT NOT NULL,
            lease_type TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Data taken from the scenario
    data_rows = [
        # (reporting_year, payment_year, lease_type, amount)
        (2016, "2017", "operating", 461),
        (2016, "2018", "operating", 390),
        (2016, "2019", "operating", 348),
        (2016, "2020", "operating", 285),
        (2016, "2021", "operating", 245),
        (2016, "Later Years", "operating", 1314),
        (2016, "Total", "operating", 3043),

        (2016, "2017", "capital", 221),
        (2016, "2018", "capital", 193),
        (2016, "2019", "capital", 179),
        (2016, "2020", "capital", 187),
        (2016, "2021", "capital", 158),
        (2016, "Later Years", "capital", 417),
        (2016, "Total", "capital", 1355),
        (2016, "Interest", "capital", -250),  # amount representing interest (negative)
        (2016, "Present Value", "capital", 1105),
    ]

    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO lease_payments (reporting_year, payment_year, lease_type, amount)
        VALUES (?, ?, ?, ?)
        """,
        data_rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for lease payments")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
