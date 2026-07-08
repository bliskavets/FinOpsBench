import argparse
import sqlite3
from pathlib import Path


###############################################################################
# Synthetic (augmented) finance database generator                            #
###############################################################################
# This generator builds on the simple version created in `synthetic_db_generator.py`.
# The schema is intentionally more elaborate so that obtaining the two numbers
# required to answer the question (volume/weather variance and transmission
# equalisation variance for the 2011-vs-2010 period) now requires **multiple
# hops** through different tables.
###############################################################################


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the augmented schema.

    Tables
    -------
    line_items
        Basic master data for each line item that might appear in a net-revenue
        bridge.  Splitting the description away from the numeric amount forces
        an indirection step.

    item_amounts
        Stores the numeric amounts for a given *line item* and a named *period*
        (for example, "2011_vs_2010").  Multiple periods per line item are
        supported so that irrelevant rows can be added easily.
    """
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS line_items (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name    TEXT    NOT NULL UNIQUE,
            category     TEXT    NOT NULL,             -- e.g. "net_revenue_variance"
            description  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS item_amounts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            line_item_id    INTEGER NOT NULL,
            period          TEXT    NOT NULL,          -- e.g. "2011_vs_2010"
            amount          REAL    NOT NULL,
            FOREIGN KEY (line_item_id) REFERENCES line_items(id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _insert_line_items(cur: sqlite3.Cursor) -> None:
    """Insert master data for a handful of line items (both relevant and noise)."""
    line_items = [
        ("volume/weather", "net_revenue_variance", "Change attributable to volume and weather"),
        (
            "transmission equalization",
            "net_revenue_variance",
            "Transmission investments subject to equalisation mechanism",
        ),
        ("other", "net_revenue_variance", "Miscellaneous revenue changes"),
        ("gross wholesale revenues", "gross_revenue", "Total gross wholesale revenues"),
        (
            "power management rider revenue",
            "gross_revenue",
            "Power management rider component of revenue",
        ),
        # A few purely distracting items
        ("fuel expense", "expense", "Fuel related expense"),
        ("purchased power expense", "expense", "Cost of purchased power"),
    ]

    cur.executemany(
        """
        INSERT OR IGNORE INTO line_items (item_name, category, description)
        VALUES (?, ?, ?);
        """,
        line_items,
    )


def _insert_item_amounts(cur: sqlite3.Cursor) -> None:
    """Insert numeric data for various periods.

    The only *essential* period for the downstream task is "2011_vs_2010" for
    the two key variances.  Additional rows serve as distractors.
    """
    # First, fetch the IDs so we can reference them.
    cur.execute("SELECT id, item_name FROM line_items;")
    id_map = {name: _id for _id, name in cur.fetchall()}

    data_rows = [
        # The two critical figures ------------------------------------------------
        # 2011 vs 2010 bridge (primary period)
        (id_map["volume/weather"], "2011_vs_2010", -4.5),
        (id_map["transmission equalization"], "2011_vs_2010", 4.5),

        # Additional – irrelevant – periods --------------------------------------
        (id_map["volume/weather"], "2010_vs_2009", -3.3),
        (id_map["transmission equalization"], "2010_vs_2009", 2.8),

        # Amounts for other items (noise) ----------------------------------------
        (id_map["other"], "2011_vs_2010", -0.4),
        (id_map["gross wholesale revenues"], "2011_vs_2010", 57.5),
        (id_map["power management rider revenue"], "2011_vs_2010", -26.9),
        (id_map["fuel expense"], "2011_vs_2010", 12.7),
        (id_map["purchased power expense"], "2011_vs_2010", -8.4),
    ]

    cur.executemany(
        """
        INSERT INTO item_amounts (line_item_id, period, amount)
        VALUES (?, ?, ?);
        """,
        data_rows,
    )


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    _insert_line_items(cur)
    _insert_item_amounts(cur)
    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite database file to create / overwrite.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # 
    # Recreate the database from scratch every time for determinism.
    # ------------------------------------------------------------------
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
