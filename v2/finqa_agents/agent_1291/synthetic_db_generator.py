import argparse
import sqlite3

# Values taken from the scenario description
DATA = {
    "jpmorgan chase": [
        (2013, 100.00),
        (2014, 109.88),
        (2015, 119.07),
        (2016, 160.23),
        (2017, 203.07),
        (2018, 189.57),
    ],
    # Extra entities added for realism (not strictly needed for the answer)
    "kbw bank index": [
        (2013, 100.00),
        (2014, 109.36),
        (2015, 109.90),
        (2016, 141.23),
        (2017, 167.49),
        (2018, 137.82),
    ],
    "s&p financial index": [
        (2013, 100.00),
        (2014, 115.18),
        (2015, 113.38),
        (2016, 139.17),
        (2017, 169.98),
        (2018, 147.82),
    ],
    "s&p 500 index": [
        (2013, 100.00),
        (2014, 113.68),
        (2015, 115.24),
        (2016, 129.02),
        (2017, 157.17),
        (2018, 150.27),
    ],
}


def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists for idempotency
    cur.execute("DROP TABLE IF EXISTS performance")

    # Table schema: company, year, cumulative_value (dollar value assuming initial 100)
    cur.execute(
        """
        CREATE TABLE performance (
            company TEXT NOT NULL,
            year INTEGER NOT NULL,
            cumulative_value REAL NOT NULL,
            PRIMARY KEY (company, year)
        )
        """
    )

    # Insert data
    for company, records in DATA.items():
        cur.executemany(
            "INSERT INTO performance (company, year, cumulative_value) VALUES (?, ?, ?)",
            [(company, year, value) for year, value in records],
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for JPMorgan return question.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
