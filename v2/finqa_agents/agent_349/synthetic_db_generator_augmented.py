import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator intentionally introduces
additional structure and distracting data so that an agent has to reason over
multiple hops (e.g., separately retrieving federal and state tax rates and then
combining them) and avoid irrelevant OCI activity in other years.

Schema overview
===============
1. federal_tax_rates(year INTEGER PRIMARY KEY, rate REAL)
2. state_tax_rates(year INTEGER PRIMARY KEY, rate REAL)
   –  The *combined* statutory rate is the sum of the two (simplified
      assumption).  Using two tables forces an agent to retrieve both and add
      them together to obtain the overall tax rate.

3. oci_components(
       component_id   INTEGER PRIMARY KEY,
       description    TEXT
   )
   –  Master list of OCI component descriptions.

4. oci_line_items(
       year               INTEGER,
       component_id       INTEGER,
       amount_before_tax  INTEGER,   -- in millions
       amount_net_of_tax  INTEGER,   -- in millions
       remains_in_equity  INTEGER,   -- 1 = sits in AOCI at year-end
       entry_type         TEXT,      -- e.g. 'adjustment', 'reclassification'
       PRIMARY KEY (year, component_id),
       FOREIGN KEY (component_id) REFERENCES oci_components(component_id)
   )

5. disclosure_footnotes(id INTEGER PRIMARY KEY, note TEXT)
   –  Purely a distraction; not needed for the correct answer.

Data highlights
===============
• 2001 is populated exactly as in the minimal DB but *split* into the new
  structure.  The only line item that remains in equity is the +4 (before-tax)
  change-in-fair-value, which nets to +2 after tax.
• Several *irrelevant* line items are inserted for years 2000 and 2002, plus an
  additional 2001 line item that does **not** remain in equity.  These rows are
  meant to mislead an unwary agent.
• Federal and state tax rates are chosen so that their simple sum equals the
  50 % blended rate used in the earlier steps (0.35 + 0.15 = 0.50).
"""

def build_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS federal_tax_rates (
            year INTEGER PRIMARY KEY,
            rate REAL NOT NULL -- decimal, e.g. 0.35 for 35 %
        );

        CREATE TABLE IF NOT EXISTS state_tax_rates (
            year INTEGER PRIMARY KEY,
            rate REAL NOT NULL -- decimal
        );

        CREATE TABLE IF NOT EXISTS oci_components (
            component_id  INTEGER PRIMARY KEY,
            description   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS oci_line_items (
            year               INTEGER NOT NULL,
            component_id       INTEGER NOT NULL,
            amount_before_tax  INTEGER NOT NULL, -- millions
            amount_net_of_tax  INTEGER NOT NULL, -- millions
            remains_in_equity  INTEGER NOT NULL, -- 1=True, 0=False
            entry_type         TEXT    NOT NULL,
            PRIMARY KEY (year, component_id),
            FOREIGN KEY (component_id) REFERENCES oci_components(component_id)
        );

        CREATE TABLE IF NOT EXISTS disclosure_footnotes (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            note TEXT NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate tax rates (federal + state)
    # ------------------------------------------------------------------
    tax_rows = {
        2000: (0.35, 0.15),
        2001: (0.35, 0.15),  # sums to 0.50 blended
        2002: (0.34, 0.14),
    }
    cur.executemany(
        "INSERT OR REPLACE INTO federal_tax_rates(year, rate) VALUES (?, ?);",
        [(yr, fed) for yr, (fed, _state) in tax_rows.items()],
    )
    cur.executemany(
        "INSERT OR REPLACE INTO state_tax_rates(year, rate) VALUES (?, ?);",
        [(yr, state) for yr, (_fed, state) in tax_rows.items()],
    )

    # ------------------------------------------------------------------
    # Populate OCI component master list
    # ------------------------------------------------------------------
    components = {
        1: "change in fair value",
        2: "reclassification to earnings",
        3: "translation adjustment",
        4: "pension liability adjustment",  # irrelevant noise
    }
    cur.executemany(
        "INSERT OR REPLACE INTO oci_components(component_id, description) VALUES (?, ?);",
        list(components.items()),
    )

    # ------------------------------------------------------------------
    # Populate OCI line items (amounts in millions)
    # ------------------------------------------------------------------
    oci_rows = [
        # ---- Year 2001 (target year) ----------------------------------
        (2001, 1,  4,  2, 1, "adjustment"),         # remains in equity –> drives answer
        (2001, 2, -32, -20, 0, "reclassification"), # does not remain
        # ---- Year 2000 (noise) ----------------------------------------
        (2000, 1,  10,  5, 1, "adjustment"),
        (2000, 3,  -8, -5, 1, "adjustment"),
        # ---- Year 2002 (noise) ----------------------------------------
        (2002, 1,  12,  6, 1, "adjustment"),
        (2002, 4,  -3, -2, 0, "reclassification"),
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO oci_line_items
            (year, component_id, amount_before_tax, amount_net_of_tax, remains_in_equity, entry_type)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        oci_rows,
    )

    # ------------------------------------------------------------------
    # Add some irrelevant footnotes for extra distraction
    # ------------------------------------------------------------------
    footnotes = [
        "The company employs derivative instruments primarily for risk management purposes.",
        "OCI balances are sensitive to movements in interest rates and foreign currency rates.",
        "Certain pension-related OCI amounts are amortized over the average remaining service life of employees.",
    ]
    cur.executemany(
        "INSERT INTO disclosure_footnotes(note) VALUES (?);",
        [(n,) for n in footnotes],
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written.")
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)
    print(f"Augmented synthetic finance DB created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
