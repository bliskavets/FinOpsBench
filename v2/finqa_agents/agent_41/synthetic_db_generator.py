import argparse
import os
import sqlite3


def create_schema(conn: sqlite3.Connection):
    """Create tables necessary for the synthetic finance scenario."""
    cursor = conn.cursor()

    # Bonds table stores high-level information about each bond issuance that the
    # company has outstanding.  Only the columns required to derive the answer
    # to the target question are included.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS bonds (
            bond_id              INTEGER PRIMARY KEY AUTOINCREMENT,
            issuer               TEXT NOT NULL,
            bond_name            TEXT NOT NULL,
            outstanding_principal_mil REAL NOT NULL, -- principal in millions of dollars
            annual_rate_pct      REAL NOT NULL,      -- stated fixed annual coupon rate (percent)
            payment_frequency    TEXT NOT NULL,      -- 'annual', 'semi-annual', etc.
            maturity_year        INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert synthetic rows that model the scenario described in the note."""
    cursor = conn.cursor()

    # 1.  Mississippi Business Finance Corporation – Industrial Revenue Bonds
    cursor.execute(
        """
        INSERT INTO bonds (
            issuer,
            bond_name,
            outstanding_principal_mil,
            annual_rate_pct,
            payment_frequency,
            maturity_year
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        (
            "Mississippi Business Finance Corporation",
            "Industrial Revenue Bonds",
            83.7,      # principal outstanding, in millions
            7.81,      # annual coupon rate (% per annum)
            "semi-annual",
            2024,
        ),
    )

    # 2.  (Noise) Gulf Opportunity Zone Industrial Development Revenue Bonds – not
    #     needed for the calculation but included to prevent trivial extraction.
    cursor.execute(
        """
        INSERT INTO bonds (
            issuer,
            bond_name,
            outstanding_principal_mil,
            annual_rate_pct,
            payment_frequency,
            maturity_year
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        (
            "Mississippi Business Finance Corporation",
            "GO Zone Industrial Development Revenue Bonds",
            21.6,
            4.55,
            "semi-annual",
            2028,
        ),
    )

    # 3.  (Noise) Unrelated corporate notes
    cursor.execute(
        """
        INSERT INTO bonds (
            issuer,
            bond_name,
            outstanding_principal_mil,
            annual_rate_pct,
            payment_frequency,
            maturity_year
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        (
            "Some Other Issuer",
            "Senior Unsecured Notes",
            500.0,
            3.25,
            "annual",
            2030,
        ),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be stored",
    )
    args = parser.parse_args()

    # Remove the database file if it exists so that script can be rerun idempotently.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
