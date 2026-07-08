import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py  ────────────────────────────────────────────
Creates a *richer* synthetic SQLite database for the Space-&-Defense scenario.
Compared with the basic version, we add extra tables, extra (distracting) data
and an additional indirection layer so that an agent must perform multiple tool
calls to reach the answer.

Schema overview
===============
1. business_units
   • id     INTEGER  PK
   • name   TEXT UNIQUE

2. financial_events   ← each row represents a discrete change (increase / decrease)
   • id                INTEGER  PK
   • business_unit_id  INTEGER  FK → business_units.id
   • year              INTEGER
   • metric            TEXT      (e.g. "operating_profit", "net_sales")
   • change_direction  TEXT      ("increase" | "decrease")
   • amount_million    REAL      (signed; positive number even for decrease –
                                  sign is implied by change_direction)
   • description       TEXT

3. event_meta  (purely distractive — **not** required for the answer)
   • id        INTEGER  PK
   • event_id  INTEGER  FK → financial_events.id
   • meta_key  TEXT
   • meta_val  TEXT

Data notes
==========
• The *latest* operating-profit *increase* event for M&FC is +80 million @ 2005.
• The *latest* operating-profit *increase* event for PT&TS is +10 million @ 2005.
  → Therefore, ratio = 80 / 10 = 8 (the ground-truth answer).
• 2006 contains only *decrease* events for both units so that naïve “take latest
  regardless of sign” strategies will fail.
• Several unrelated business units and events are inserted to increase noise.
"""

# ---------------------------------------------------------------------------
# Data to populate the tables ------------------------------------------------
# ---------------------------------------------------------------------------
BUSINESS_UNITS = [
    "M&FC",        # Missiles & Fire Control
    "PT&TS",       # Platform, Training & Technical Services
    "MS2",         # Maritime Systems & Sensors (distractor)
    "S&DMS",       # Strategic & Defensive Missile Systems (distractor)
    "Space Transp",# Space Transportation (distractor – with unicode)
]

augmented_events = [
    # (unit, year, metric, direction, amount, description)
    # ------------------------------------------------------------------
    #  Main events required for the answer (latest **increase** = 2005 )
    ("M&FC",   2005, "operating_profit", "increase", 80.0, "Fire-control & air-defence programmes"),
    ("PT&TS",  2005, "operating_profit", "increase", 10.0, "Simulation & training programmes"),
    #  Older increases – potential red-herrings --------------------------------
    ("M&FC",   2004, "operating_profit", "increase", 30.0, "Legacy improvement"),
    ("PT&TS",  2004, "operating_profit", "increase",  5.0, "Legacy improvement"),
    #  2006: only **decreases** for target units --------------------------------
    ("M&FC",   2006, "operating_profit", "decrease", 15.0, "Programme cancellations"),
    ("PT&TS",  2006, "operating_profit", "decrease",  4.0, "Contract delays"),
    #  Distractor business units & metrics -------------------------------------
    ("MS2",    2005, "operating_profit", "increase", 50.0, "Surface systems performance"),
    ("S&DMS",  2005, "operating_profit", "increase", 26.0, "Fleet ballistic missile & defence"),
    ("Space Transp", 2005, "operating_profit", "increase", 39.0, "Atlas risk-reduction"),
    ("M&FC",   2005, "net_sales",       "increase", 120.0, "Higher volume – net sales (distractor)"),
]

# Some random meta-data key/val pairs (noise) ---------------------------------
META_KEYS = [
    ("prepared_by", ["analyst-a", "analyst-b", "auto-ingest"]),
    ("source_doc",  ["10-K", "Investor deck", "Press release"]),
    ("confidence",  ["high", "medium", "low"]),
]

# ---------------------------------------------------------------------------
# Database creation helper ---------------------------------------------------
# ---------------------------------------------------------------------------

def create_db(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # Start fresh every time for reproducibility

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE business_units (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_events (
            id               INTEGER PRIMARY KEY,
            business_unit_id INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            metric           TEXT NOT NULL,
            change_direction TEXT CHECK(change_direction IN ('increase','decrease')) NOT NULL,
            amount_million   REAL  NOT NULL,
            description      TEXT,
            FOREIGN KEY(business_unit_id) REFERENCES business_units(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE event_meta (
            id       INTEGER PRIMARY KEY,
            event_id INTEGER NOT NULL,
            meta_key TEXT,
            meta_val TEXT,
            FOREIGN KEY(event_id) REFERENCES financial_events(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert business units
    # ------------------------------------------------------------------
    unit_id = {}
    for name in BUSINESS_UNITS:
        cur.execute("INSERT INTO business_units(name) VALUES (?)", (name,))
        unit_id[name] = cur.lastrowid

    # ------------------------------------------------------------------
    # Insert financial events
    # ------------------------------------------------------------------
    for unit, year, metric, direction, amt, desc in augmented_events:
        cur.execute(
            """
            INSERT INTO financial_events (business_unit_id, year, metric, change_direction, amount_million, description)
            VALUES (?,?,?,?,?,?)
            """,
            (unit_id[unit], year, metric, direction, amt, desc),
        )
        evt_id = cur.lastrowid

        # Add some random meta-data rows (irrelevant for the answer)
        for key, choices in META_KEYS:
            if random.random() < 0.6:  # sparsify
                cur.execute(
                    "INSERT INTO event_meta(event_id, meta_key, meta_val) VALUES (?,?,?)",
                    (evt_id, key, random.choice(choices)),
                )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("Synthetic DB generator – augmented version")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
