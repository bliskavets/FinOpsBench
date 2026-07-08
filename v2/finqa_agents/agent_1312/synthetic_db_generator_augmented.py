import argparse
import os
import sqlite3
import random


def create_augmented_database(db_path: str):
    """Create a richer SQLite schema that still contains the MST operating
    profit information needed to answer the question but is padded with extra
    segments, metrics, years, and completely irrelevant tables so that the
    reasoning path becomes longer and more confusing for an agent.
    """

    # Over-write if it already exists so the generator is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Core financial schema (now multi-table, normalised)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE segments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_code    TEXT UNIQUE NOT NULL,
            segment_name    TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_code  TEXT UNIQUE NOT NULL,
            description  TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financials (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id   INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            metric_id    INTEGER NOT NULL,
            value        REAL NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id),
            FOREIGN KEY(metric_id)  REFERENCES metrics(id),
            UNIQUE(segment_id, fiscal_year, metric_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Irrelevant distraction table (not used in solution)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE executive_comments (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER,
            fiscal_year INTEGER,
            comment    TEXT,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    segments = [
        ("MST", "Mission Systems & Training"),
        ("AERO", "Aeronautics"),
        ("SPACE", "Space Systems"),
        ("MFC", "Missiles & Fire Control"),
    ]
    cur.executemany("INSERT INTO segments (segment_code, segment_name) VALUES (?, ?);", segments)

    metrics = [
        ("OPER_PROF", "Operating profit in millions"),
        ("NET_SALES", "Net sales in millions"),
        ("BACKLOG", "Backlog at year-end in millions"),
        ("OPER_MARGIN", "Operating margin percentage"),
    ]
    cur.executemany("INSERT INTO metrics (metric_code, description) VALUES (?, ?);", metrics)

    # Helper maps id look-ups
    cur.execute("SELECT segment_code, id FROM segments;")
    seg_id = {code: sid for code, sid in cur.fetchall()}
    cur.execute("SELECT metric_code, id FROM metrics;")
    met_id = {code: mid for code, mid in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert synthetic financial numbers.
    # For non-MST rows we generate random plausible values to clutter the DB.
    # ------------------------------------------------------------------
    random.seed(42)

    # Years we will cover – include extra years to mislead the agent
    years = list(range(2010, 2016))  # 2010-2015 inclusive

    financial_rows = []

    # 1) Ground-truth MST operating profit values (the key data for answer)
    mst_op_values = {
        2011: 645.0,
        2012: 737.0,
        2013: 905.0,
    }
    for y, v in mst_op_values.items():
        financial_rows.append(
            (seg_id["MST"], y, met_id["OPER_PROF"], v)
        )

    # Also fill MST for other metrics & extra years with noise
    for y in years:
        # Skip if we already inserted the operating profit for that year
        if (seg_id["MST"], y, met_id["OPER_PROF"], mst_op_values.get(y)) in financial_rows:
            pass  # already added
        else:
            # create some dummy operating profit values outside 2011-2013
            op_val = random.uniform(600, 950)
            financial_rows.append((seg_id["MST"], y, met_id["OPER_PROF"], op_val))

        # Add other metrics for MST
        net_sales = random.uniform(6500, 8000)
        backlog = random.uniform(10000, 12000)
        oper_margin = random.uniform(8, 13)
        financial_rows.extend(
            [
                (seg_id["MST"], y, met_id["NET_SALES"], net_sales),
                (seg_id["MST"], y, met_id["BACKLOG"], backlog),
                (seg_id["MST"], y, met_id["OPER_MARGIN"], oper_margin),
            ]
        )

    # 2) Insert random data for other segments to create noise
    for seg in ["AERO", "SPACE", "MFC"]:
        for y in years:
            financial_rows.append(
                (seg_id[seg], y, met_id["OPER_PROF"], random.uniform(500, 1500))
            )
            financial_rows.append(
                (seg_id[seg], y, met_id["NET_SALES"], random.uniform(7000, 15000))
            )
            financial_rows.append(
                (seg_id[seg], y, met_id["BACKLOG"], random.uniform(8000, 20000))
            )
            financial_rows.append(
                (seg_id[seg], y, met_id["OPER_MARGIN"], random.uniform(7, 15))
            )

    # Bulk insert
    cur.executemany(
        "INSERT INTO financials (segment_id, fiscal_year, metric_id, value) VALUES (?, ?, ?, ?);",
        financial_rows,
    )

    # 3) Insert irrelevant comments
    for seg_code in seg_id:
        for y in years:
            cur.execute(
                "INSERT INTO executive_comments (segment_id, fiscal_year, comment) VALUES (?, ?, ?);",
                (seg_id[seg_code], y, f"Commentary for {seg_code} in {y} – lorem ipsum."),
            )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file to generate",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
