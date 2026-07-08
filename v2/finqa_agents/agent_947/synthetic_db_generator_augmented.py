import argparse
import sqlite3
from pathlib import Path
import random

# ---------------------------------------------------------------------------
# Helper functions to build a slightly more complex schema than the original
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core reference tables --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Financial facts recorded in an EAV-like manner -------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,              -- e.g.  "net_sales", "operating_earnings"
            value REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    # Snapshots capture a given fiscal year's consolidated-share landscape ---
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            notes TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_details (
            snapshot_id INTEGER NOT NULL,
            segment_id INTEGER NOT NULL,
            share_percent REAL NOT NULL,     -- percentage of consolidated sales
            FOREIGN KEY (snapshot_id) REFERENCES share_snapshots(id),
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    # Region split (not needed for the answer but adds noise) ----------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS region_sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            region_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            net_sales_millions REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (region_id) REFERENCES regions(id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Populate with synthetic – yet consistent – data
# ---------------------------------------------------------------------------

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert segments --------------------------------------------------------
    segments = [
        "Enterprise Mobility Solutions",  # The segment we care about
        "Network Infrastructure",
        "Connected Home",
    ]
    for seg in segments:
        cur.execute("INSERT OR IGNORE INTO segments (name) VALUES (?)", (seg,))

    # Grab ids for later use
    cur.execute("SELECT id, name FROM segments")
    seg_id_map = {name: seg_id for seg_id, name in cur.fetchall()}

    # Insert regions (pure distraction) --------------------------------------
    regions = ["North America", "EMEA", "Latin America", "Asia-Pacific"]
    for region in regions:
        cur.execute("INSERT OR IGNORE INTO regions (name) VALUES (?)", (region,))

    # Map of region ids
    cur.execute("SELECT id, name FROM regions")
    region_id_map = {name: rid for rid, name in cur.fetchall()}

    # Insert financial metrics ----------------------------------------------
    financial_records = []
    # Enterprise Mobility Solutions (EMS) – real numbers for net sales
    financial_records.extend([
        (seg_id_map["Enterprise Mobility Solutions"], 2009, "net_sales", 7008.0),
        (seg_id_map["Enterprise Mobility Solutions"], 2008, "net_sales", 8093.0),
        (seg_id_map["Enterprise Mobility Solutions"], 2007, "net_sales", 7729.0),
    ])
    # Add some unrelated metrics & segments to increase noise
    for yr in (2009, 2008, 2007):
        financial_records.append((seg_id_map["Enterprise Mobility Solutions"], yr, "operating_earnings", random.uniform(1000, 2000)))
        financial_records.append((seg_id_map["Network Infrastructure"], yr, "net_sales", random.uniform(5000, 15000)))
        financial_records.append((seg_id_map["Connected Home"], yr, "net_sales", random.uniform(2000, 8000)))

    cur.executemany(
        """
        INSERT INTO segment_financials (segment_id, year, metric, value)
        VALUES (?,?,?,?)
        """,
        financial_records,
    )

    # Share-of-consolidated snapshots ---------------------------------------
    snapshots = [2009, 2008, 2007]
    for year in snapshots:
        cur.execute("INSERT INTO share_snapshots (year, notes) VALUES (?,?)", (year, f"Auto-generated snapshot for {year}"))

    # Fetch snapshot ids
    cur.execute("SELECT id, year FROM share_snapshots")
    snapshot_id_map = {year: sid for sid, year in cur.fetchall()}

    share_detail_records = []
    # The real percentages for EMS (needed for the question)
    share_detail_records.append((snapshot_id_map[2009], seg_id_map["Enterprise Mobility Solutions"], 32.0))
    share_detail_records.append((snapshot_id_map[2008], seg_id_map["Enterprise Mobility Solutions"], 27.0))
    share_detail_records.append((snapshot_id_map[2007], seg_id_map["Enterprise Mobility Solutions"], 21.0))

    # Add some dummy shares for other segments (they don't need to sum to 100 – synthetic!)
    for year in snapshots:
        for seg in ("Network Infrastructure", "Connected Home"):
            share_detail_records.append(
                (
                    snapshot_id_map[year],
                    seg_id_map[seg],
                    random.uniform(10, 50),
                )
            )

    cur.executemany(
        """
        INSERT INTO share_details (snapshot_id, segment_id, share_percent)
        VALUES (?,?,?)
        """,
        share_detail_records,
    )

    # Region sales (purely distractive) -------------------------------------
    region_sales_records = []
    for seg_name in segments:
        for yr in (2009, 2008, 2007):
            remaining = (
                7008.0 if (seg_name == "Enterprise Mobility Solutions" and yr == 2009) else
                8093.0 if (seg_name == "Enterprise Mobility Solutions" and yr == 2008) else
                7729.0 if (seg_name == "Enterprise Mobility Solutions" and yr == 2007) else
                random.uniform(4000, 12000)
            )
            # Randomly distribute across regions
            shares = [random.random() for _ in regions]
            total = sum(shares)
            shares = [s / total for s in shares]
            for region, frac in zip(regions, shares):
                region_sales_records.append(
                    (
                        seg_id_map[seg_name],
                        region_id_map[region],
                        yr,
                        round(remaining * frac, 2),
                    )
                )

    cur.executemany(
        """
        INSERT INTO region_sales (segment_id, region_id, year, net_sales_millions)
        VALUES (?,?,?,?)
        """,
        region_sales_records,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# DB generator entry point ---------------------------------------------------
# ---------------------------------------------------------------------------

def generate_db(output_path: Path):
    # Ensure directory exists & recreate DB
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        output_path.unlink()

    conn = sqlite3.connect(output_path)
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created",
    )
    args = parser.parse_args()

    generate_db(Path(args.output))


if __name__ == "__main__":
    main()
