import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create SQLite database with performance data needed for the task."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Drop table if exists for idempotency during regeneration
    cursor.execute("DROP TABLE IF EXISTS performance")

    # Create a simple table that stores yearly cumulative return values
    cursor.execute(
        """
        CREATE TABLE performance (
            year INTEGER NOT NULL,
            entity TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, entity)
        )
        """
    )

    # Data extracted from the scenario description
    data = {
        2006: {"cme group inc.": 139.48, "s&p 500": 115.80},
        2007: {"cme group inc.": 188.81, "s&p 500": 122.16},
        2008: {"cme group inc.": 58.66,  "s&p 500": 76.96},
        2009: {"cme group inc.": 96.37,  "s&p 500": 97.33},
        2010: {"cme group inc.": 93.73,  "s&p 500": 111.99},
    }

    # Insert rows into table
    records = [
        (yr, entity.lower(), value)  # normalize entity names to lowercase
        for yr, entities in data.items()
        for entity, value in entities.items()
    ]
    cursor.executemany(
        "INSERT INTO performance (year, entity, value) VALUES (?, ?, ?)", records
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    create_db(output_path)


if __name__ == "__main__":
    main()
