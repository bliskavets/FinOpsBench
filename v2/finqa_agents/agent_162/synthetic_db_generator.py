import argparse
import sqlite3

# Values extracted from the scenario markdown table. All numbers are already
# expressed in millions as integers in the source.
DATA = [
    # category, year, value (in millions)
    ("interest rates", 2017, 40),
    ("interest rates", 2016, 45),
    ("interest rates", 2015, 47),

    ("equity prices", 2017, 24),
    ("equity prices", 2016, 25),
    ("equity prices", 2015, 26),

    ("currency rates", 2017, 12),
    ("currency rates", 2016, 21),
    ("currency rates", 2015, 30),

    ("commodity prices", 2017, 13),
    ("commodity prices", 2016, 17),
    ("commodity prices", 2015, 20),

    ("diversification effect", 2017, -35),
    ("diversification effect", 2016, -45),
    ("diversification effect", 2015, -47),

    ("total", 2017, 54),
    ("total", 2016, 63),
    ("total", 2015, 76),
]

def create_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it exists to guarantee idempotence when regenerating.
    cur.execute("DROP TABLE IF EXISTS avg_daily_var")

    # A very small schema representing the needed information.
    cur.execute(
        """
        CREATE TABLE avg_daily_var (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            value_million REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO avg_daily_var (category, year, value_million) VALUES (?, ?, ?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for VaR question.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Where to save the SQLite database.",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
