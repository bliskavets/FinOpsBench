import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic DB Generator for the cash-flow scenario
# ---------------------------------------------------------------------------
# The database is minimal for the initial (non-augmented) environment.          
# A single table – cash_flow – is enough to answer the question:
#   "In 2005 what was the ratio of the cash used in investing activities to
#    the financing activities?"                                               
#                                                                              
# Table: cash_flow                                                             
#   id         INTEGER  primary key autoincrement                              
#   year       INTEGER                                                        
#   category   TEXT        (e.g. “cash used in investing activities”)          
#   amount     REAL        signed number, millions of dollars                 
#                                                                              
# Only the records that are strictly necessary are inserted, but we also keep 
# the other two years from the narrative so that simple heuristics based on    
# row-count will not immediately expose the answer.                            
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cash_flow (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Data copied from the markdown table in the scenario description
    rows = [
        # year, category, amount (millions of dollars)
        (2006, "cash provided by operating activities", 2880),
        (2006, "cash used in investing activities", -2042),
        (2006, "cash used in financing activities", -784),
        (2006, "net change in cash and cash equivalents", 54),

        (2005, "cash provided by operating activities", 2595),
        (2005, "cash used in investing activities", -2047),
        (2005, "cash used in financing activities", -752),
        (2005, "net change in cash and cash equivalents", -204),

        (2004, "cash provided by operating activities", 2257),
        (2004, "cash used in investing activities", -1732),
        (2004, "cash used in financing activities", -75),
        (2004, "net change in cash and cash equivalents", 450),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO cash_flow (year, category, amount) VALUES (?,?,?);",
        rows,
    )
    conn.commit()


def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # fresh build each time
    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Synthetic finance database created at {db_path.absolute()}")


if __name__ == "__main__":
    main()
