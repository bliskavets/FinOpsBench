import argparse
import sqlite3

# Raw markdown-style table extracted from the scenario description.  
# We intentionally keep only the rows & columns that are really necessary
# for answering the question so that the first version of the database
# stays simple; complexity will be added in the augmented version.
RAW_TABLE = """
||4/09|4/10|4/11|4/12|4/13|4/14|
|-|-|-|-|-|-|-|
|netapp inc .|$ 100.00|$ 189.45|$ 284.75|$ 212.19|$ 190.66|$ 197.58|
|nasdaq composite|100.00|144.63|170.44|182.57|202.25|253.22|
|s&p 500|100.00|138.84|162.75|170.49|199.29|240.02|
|s&p 500 information technology|100.00|143.49|162.37|186.06|189.18|236.12|
"""


def parse_table(table_md: str):
    """Parse the markdown table and return an iterable of tuples:
    (entity, date, value)
    """
    lines = [ln.strip() for ln in table_md.strip().splitlines() if ln.strip()]
    # Header row (index 0) has the dates
    headers = [h for h in lines[0].split('|') if h][1:]  # skip first empty header
    # Remove markdown divider line (index 1)
    data_rows = lines[2:]

    for row in data_rows:
        cells = [c for c in row.split('|') if c]
        entity = cells[0].strip().lower()  # normalise case
        for date_str, cell in zip(headers, cells[1:]):
            cleaned = cell.replace('$', '').replace(',', '').strip()
            try:
                value = float(cleaned)
            except ValueError:
                continue  # skip if not numeric
            yield entity, date_str.strip(), value


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table. Simple schema for the first stage.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cumulative_returns (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            entity TEXT NOT NULL,
            date   TEXT NOT NULL,
            value  REAL NOT NULL
        )
        """
    )

    # Populate the table
    records = list(parse_table(RAW_TABLE))
    cur.executemany(
        "INSERT INTO cumulative_returns (entity, date, value) VALUES (?, ?, ?)",
        records,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be stored",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
