import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: Path):
    """Create a synthetic finance SQLite database with the minimal schema needed
    to compute the percentage of goodwill to total purchase price for the
    January 29, 2007 ICOS acquisition.
    """
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove existing database to allow re-generation
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Table: acquisitions
    #   id                – primary key for an acquisition event
    #   company           – name of the company acquired / deal reference
    #   acquisition_date  – ISO date string (YYYY-MM-DD)
    #   total_purchase_price – aggregate cash purchase price (in USD millions)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id                  INTEGER PRIMARY KEY,
            company             TEXT NOT NULL,
            acquisition_date    TEXT NOT NULL,
            total_purchase_price REAL NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Table: acquisition_line_items
    #   id             – primary key
    #   acquisition_id – FK referencing acquisitions.id
    #   item_name      – description of the asset / liability
    #   item_value     – fair value at acquisition date (in USD millions)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisition_line_items (
            id              INTEGER PRIMARY KEY,
            acquisition_id  INTEGER NOT NULL,
            item_name       TEXT NOT NULL,
            item_value      REAL NOT NULL,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate the tables with the ICOS acquisition data
    # ---------------------------------------------------------------------
    # Acquisition header row
    icos_id = 1
    cur.execute(
        """
        INSERT INTO acquisitions (id, company, acquisition_date, total_purchase_price)
        VALUES (?, ?, ?, ?);
        """,
        (icos_id, "ICOS", "2007-01-29", 2320.7),
    )

    # Line items (only those necessary to answer the question, plus a couple
    # of extras to resemble the provided table)
    line_items = [
        (icos_id, "cash and short-term investments", 197.7),
        (icos_id, "developed product technology (cialis)", 1659.9),
        (icos_id, "tax benefit of net operating losses", 404.1),
        (icos_id, "goodwill", 646.7),
        (icos_id, "long-term debt assumed", -275.6),
        (icos_id, "deferred taxes", -583.5),
        (icos_id, "other assets and liabilities net", -32.1),
        (icos_id, "acquired in-process research and development", 303.5),
    ]
    cur.executemany(
        """
        INSERT INTO acquisition_line_items (acquisition_id, item_name, item_value)
        VALUES (?, ?, ?);
        """,
        line_items,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the output SQLite database file."
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()