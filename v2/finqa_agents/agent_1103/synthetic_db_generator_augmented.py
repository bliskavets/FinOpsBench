import argparse
import sqlite3
import os

########################################################
# Synthetic DB Generator (Augmented Version)           #
########################################################
#  - Introduces multiple tables and irrelevant records #
#  - Splits data across segment-level and business line #
#    level to lengthen the reasoning chain.            #
########################################################

def create_schema(conn: sqlite3.Connection):
    """Create the augmented schema with several related tables."""

    # Top-level business segments
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Metrics recorded at the segment level (e.g. Operating Profit)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value INTEGER NOT NULL,
            PRIMARY KEY (segment_id, year, metric_name),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    # Business lines that belong to a segment
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS business_lines (
            line_id INTEGER PRIMARY KEY,
            segment_id INTEGER NOT NULL,
            code TEXT NOT NULL,
            name TEXT NOT NULL,
            UNIQUE(segment_id, code),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    # Metrics for each business line (e.g. line-level Net Sales)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS line_financials (
            line_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value INTEGER NOT NULL,
            PRIMARY KEY (line_id, year, metric_name),
            FOREIGN KEY (line_id) REFERENCES business_lines(line_id)
        );
        """
    )

    conn.commit()


def populate_segments(conn: sqlite3.Connection):
    """Insert a few segments (one of them holds the real answer)."""
    segments = [
        (1, "Electronic Systems"),
        (2, "Aeronautics"),
        (3, "Space Systems"),  # decoy segment
    ]
    conn.executemany("INSERT OR REPLACE INTO segments (segment_id, name) VALUES (?, ?);", segments)
    conn.commit()


def populate_business_lines(conn: sqlite3.Connection):
    """Populate business lines for each segment."""
    lines = [
        # Electronic Systems (segment_id = 1)
        (1, 1, "MS2", "Mission Systems & Sensors"),
        (2, 1, "MFC", "Missiles & Fire Control"),
        (3, 1, "GTL", "Global Training & Logistics"),
        # Aeronautics (segment_id = 2) – decoy lines
        (4, 2, "F35", "F-35 Program"),
        (5, 2, "F22", "F-22 Program"),
        # Space Systems (segment_id = 3) – decoy lines
        (6, 3, "SatOps", "Satellite Operations"),
        (7, 3, "Launch", "Launch Services"),
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO business_lines (line_id, segment_id, code, name) VALUES (?, ?, ?, ?);",
        lines,
    )
    conn.commit()


def populate_financial_metrics(conn: sqlite3.Connection):
    """Insert segment-level financial metrics (net sales, operating profit, etc.)."""
    rows = [
        # Electronic Systems (segment_id = 1)
        (1, 2010, "net_sales", 14363),
        (1, 2010, "operating_profit", 1712),
        (1, 2010, "operating_margin_bps", 1190),  # basis-points just as decoy
        (1, 2009, "net_sales", 13532),
        (1, 2009, "operating_profit", 1660),
        (1, 2009, "backlog", 23100),
        (1, 2008, "net_sales", 12803),
        (1, 2008, "operating_profit", 1583),
        (1, 2008, "backlog", 23500),

        # Aeronautics (segment_id = 2) – decoy data
        (2, 2009, "net_sales", 15432),
        (2, 2009, "operating_profit", 1350),
        (2, 2010, "net_sales", 16750),
        (2, 2010, "operating_profit", 1425),

        # Space Systems (segment_id = 3) – decoy data
        (3, 2009, "net_sales", 9100),
        (3, 2009, "operating_profit", 980),
        (3, 2010, "net_sales", 9450),
        (3, 2010, "operating_profit", 1020),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO financial_metrics (segment_id, year, metric_name, value)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def populate_line_financials(conn: sqlite3.Connection):
    """Insert net sales at business-line granularity (only required metric)."""
    rows = [
        # -------- ELECTRONIC SYSTEMS (segment_id=1) ---------
        # 2010 breakdown: sums to 14,363
        (1, 2010, "net_sales", 4594),  # MS2
        (2, 2010, "net_sales", 5316),  # MFC
        (3, 2010, "net_sales", 4453),  # GTL
        # 2009 breakdown: sums to 13,532 (needed year!)
        (1, 2009, "net_sales", 4500),
        (2, 2009, "net_sales", 5000),
        (3, 2009, "net_sales", 4032),
        # 2008 breakdown: sums to 12,803
        (1, 2008, "net_sales", 4100),
        (2, 2008, "net_sales", 4700),
        (3, 2008, "net_sales", 4003),

        # ---------- AERONAUTICS (segment_id=2) – decoy ---------
        (4, 2009, "net_sales", 6000),
        (5, 2009, "net_sales", 9432),
        (4, 2010, "net_sales", 6550),
        (5, 2010, "net_sales", 10200),

        # ---------- SPACE SYSTEMS (segment_id=3) – decoy ---------
        (6, 2009, "net_sales", 4300),
        (7, 2009, "net_sales", 4800),
        (6, 2010, "net_sales", 4550),
        (7, 2010, "net_sales", 4900),
    ]
    conn.executemany(
        """
        INSERT OR REPLACE INTO line_financials (line_id, year, metric_name, value)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def generate_database(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_segments(conn)
        populate_business_lines(conn)
        populate_financial_metrics(conn)
        populate_line_financials(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output SQLite DB file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()