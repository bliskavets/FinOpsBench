import sqlite3, argparse, os, sys

def create_database(db_path: str):
    """Create a tiny synthetic finance-like database that stores basic network metrics
    for the railroad company. Only the information required to compute the
    requested percentage is stored here.
    """
    # Remove existing DB to have a clean state for repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A very small schema that is still realistic: a table that could contain
    # multiple years of network mileage statistics.
    cur.execute(
        """
        CREATE TABLE railroad_network_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            total_route_miles INTEGER NOT NULL,
            owned_route_miles INTEGER NOT NULL,
            trackage_rights_miles INTEGER GENERATED ALWAYS AS (
                total_route_miles - owned_route_miles
            ) VIRTUAL
        );
        """
    )

    # Insert the single row we need (the fiscal year itself is irrelevant for the
    # answer, but makes the schema look realistic and lets us extend later).
    cur.execute(
        """
        INSERT INTO railroad_network_stats (fiscal_year, total_route_miles, owned_route_miles)
        VALUES (?, ?, ?);
        """,
        (2017, 32122, 26042),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance database for the Union Pacific scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB should be stored")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()