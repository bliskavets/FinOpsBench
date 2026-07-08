import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic Finance Database Generator – AUGMENTED VERSION
# ---------------------------------------------------------------------------
# Compared with the minimal database, this schema introduces a richer, more
# realistic financial reporting structure:
#     • segments           – e.g. “Investing & Lending”, “Investment Banking”.
#     • line_items         – revenue line-items that belong to a segment.
#     • revenues           – monetary values (in millions USD) per year.
#
# Additional noise (other segments & line-items) is injected so that agents
# must navigate several hops and ignore irrelevant data when answering the
# target question.
# ---------------------------------------------------------------------------

INVESTING_LENDING_DATA = {
    2012: {
        "Equity Securities": 2800,
        "Debt Securities and Loans": 1850,
        "Other": 1241,
    },
    2013: {
        "Equity Securities": 3930,
        "Debt Securities and Loans": 1947,
        "Other": 1141,
    },
    2014: {
        "Equity Securities": 3813,
        "Debt Securities and Loans": 2165,
        "Other": 847,
    },
}

# Helper for synthetic noise --------------------------------------------------
OTHER_SEGMENTS = {
    "Investment Banking": ["Advisory", "Underwriting"],
    "Institutional Client Services": ["Fixed Income, Currency and Commodities", "Equities"],
    "Investment Management": ["Management and other fees", "Incentive fees"]
}

random.seed(42)  # Deterministic faux-data so that DB generation is reproducible


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Remove existing objects so script is idempotent ------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS revenues;
        DROP TABLE IF EXISTS line_items;
        DROP TABLE IF EXISTS segments;
        """
    )

    # Schema ----------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE segments (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE line_items (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            name       TEXT NOT NULL,
            UNIQUE(segment_id, name),
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );

        CREATE TABLE revenues (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            line_item_id  INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (line_item_id) REFERENCES line_items(id)
        );
        """
    )

    # Utility closures -------------------------------------------------------
    def insert_segment(name: str) -> int:
        cur.execute("INSERT INTO segments(name) VALUES (?)", (name,))
        return cur.lastrowid

    def insert_line_item(segment_id: int, item_name: str) -> int:
        cur.execute(
            "INSERT INTO line_items(segment_id, name) VALUES (?, ?)",
            (segment_id, item_name),
        )
        return cur.lastrowid

    # 1. Core segment – Investing & Lending ---------------------------------
    investing_segment_id = insert_segment("Investing & Lending")

    # Insert real line-items and computed Total Net Revenues -----------------
    for item in {k for yr in INVESTING_LENDING_DATA.values() for k in yr.keys()}:
        insert_line_item(investing_segment_id, item)
    insert_line_item(investing_segment_id, "Total Net Revenues")

    # 2. Additional segments (noise) ----------------------------------------
    other_segment_ids = {}
    for seg_name in OTHER_SEGMENTS.keys():
        other_segment_ids[seg_name] = insert_segment(seg_name)
        for item in OTHER_SEGMENTS[seg_name]:
            insert_line_item(other_segment_ids[seg_name], item)
        insert_line_item(other_segment_ids[seg_name], "Total Net Revenues")

    # 3. Populate revenue rows ----------------------------------------------
    #    a) Investing & Lending (true values)
    line_item_id_cache = {}

    # Helper to obtain line_item_id quickly
    def get_line_item_id(segment_id: int, item_name: str) -> int:
        key = (segment_id, item_name)
        if key in line_item_id_cache:
            return line_item_id_cache[key]
        cur.execute(
            "SELECT id FROM line_items WHERE segment_id = ? AND name = ?",
            (segment_id, item_name),
        )
        row = cur.fetchone()
        if not row:
            raise RuntimeError(f"Line-item '{item_name}' not found for segment_id {segment_id}")
        line_item_id_cache[key] = row[0]
        return row[0]

    # Actual data for Investing & Lending
    for year, lines in INVESTING_LENDING_DATA.items():
        total = 0.0
        for item_name, amount in lines.items():
            total += amount
            cur.execute(
                "INSERT INTO revenues(line_item_id, year, amount_millions) VALUES (?, ?, ?)",
                (get_line_item_id(investing_segment_id, item_name), year, amount),
            )
        # insert total net revenues line
        cur.execute(
            "INSERT INTO revenues(line_item_id, year, amount_millions) VALUES (?, ?, ?)",
            (
                get_line_item_id(investing_segment_id, "Total Net Revenues"),
                year,
                total,
            ),
        )

    #    b) Noise segments – random plausible numbers -----------------------
    for seg_name, item_names in OTHER_SEGMENTS.items():
        seg_id = other_segment_ids[seg_name]
        for year in [2012, 2013, 2014]:
            subtotal = 0.0
            for item_name in item_names:
                amount = random.randint(1000, 6000)  # millions
                subtotal += amount
                cur.execute(
                    "INSERT INTO revenues(line_item_id, year, amount_millions) VALUES (?, ?, ?)",
                    (get_line_item_id(seg_id, item_name), year, amount),
                )
            # total line
            cur.execute(
                "INSERT INTO revenues(line_item_id, year, amount_millions) VALUES (?, ?, ?)",
                (get_line_item_id(seg_id, "Total Net Revenues"), year, subtotal),
            )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))