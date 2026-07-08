import argparse
import sqlite3
from pathlib import Path
import random
import string

"""
Synthetic Database Generator (augmented version)
------------------------------------------------
This script builds a significantly richer SQLite database than the minimal one
from the earlier step.  The new schema is designed so that an agent must walk
through several tables – and ignore numerous distracting rows – in order to
calculate the percentage of *net proceeds* that came from the floating-rate
notes due in 2015 and 2016.

Schema
======
1. debt_instruments
   • id               INTEGER  PK
   • description      TEXT
   • maturity_year    INTEGER
   • interest_type    TEXT      -- "floating" / "fixed" / etc.
   • coupon_or_spread TEXT      -- e.g. "LIBOR+0.45%" or "1.20%"
   • amount_millions  REAL

2. proceeds_summary
   • id               INTEGER  PK
   • proceeds_category TEXT     -- e.g. "net proceeds", "gross proceeds"
   • amount_millions   REAL

3. instrument_proceeds_link     -- many-to-many so we can flexibly relate
   • instrument_id     INTEGER  (FK debt_instruments.id)
   • proceeds_id       INTEGER  (FK proceeds_summary.id)

The two floating-rate instruments and the two fixed-rate instruments that are
relevant to the question are linked to the *net proceeds* row in the
`proceeds_summary` table.  Numerous additional noise instruments / proceeds
rows are inserted to obscure the direct path.
"""

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _random_description(prefix: str) -> str:
    """Generate a random instrument description for noise rows."""
    rand_suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
    return f"{prefix} {rand_suffix}"


def build_augmented_db(db_path: Path):
    # Ensure parent dir exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # (Re)create database afresh
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old tables if present (idempotent)
    cur.executescript(
        """
        DROP TABLE IF EXISTS instrument_proceeds_link;
        DROP TABLE IF EXISTS debt_instruments;
        DROP TABLE IF EXISTS proceeds_summary;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE debt_instruments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            maturity_year INTEGER NOT NULL,
            interest_type TEXT NOT NULL,
            coupon_or_spread TEXT,
            amount_millions REAL NOT NULL
        );

        CREATE TABLE proceeds_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proceeds_category TEXT NOT NULL,
            amount_millions REAL NOT NULL
        );

        CREATE TABLE instrument_proceeds_link (
            instrument_id INTEGER NOT NULL,
            proceeds_id INTEGER NOT NULL,
            FOREIGN KEY(instrument_id) REFERENCES debt_instruments(id),
            FOREIGN KEY(proceeds_id)   REFERENCES proceeds_summary(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert core (truthful) rows
    # ------------------------------------------------------------------
    core_instruments = [
        # description                                 year  type      coupon/spread  amount
        ("Floating rate senior notes due December 15 2015", 2015, "floating", "LIBOR+0.45%", 500.0),
        ("Floating rate senior notes due December 15 2016", 2016, "floating", "LIBOR+0.54%", 350.0),
        ("1.20% senior notes due December 15 2016",          2016, "fixed",    "1.20%",       650.0),
        ("2.25% senior notes due December 15 2018",          2018, "fixed",    "2.25%",       750.0),
    ]

    cur.executemany(
        """
        INSERT INTO debt_instruments (description, maturity_year, interest_type, coupon_or_spread, amount_millions)
        VALUES (?, ?, ?, ?, ?);
        """,
        core_instruments,
    )

    # Grab the assigned IDs so we can link later
    cur.execute("SELECT id FROM debt_instruments ORDER BY id LIMIT 4;")
    core_ids = [row[0] for row in cur.fetchall()]

    # Insert proceeds rows (one core & additional noise)
    cur.execute(
        "INSERT INTO proceeds_summary (proceeds_category, amount_millions) VALUES (?, ?);",
        ("net proceeds", 2248.0),
    )
    net_proceeds_id = cur.lastrowid

    # Some distractor proceeds rows
    extra_proceeds = [
        ("gross proceeds", 2300.0),
        ("european issuance proceeds", 1800.0),
        ("canadian divestiture proceeds", 2000.0),
    ]
    cur.executemany(
        "INSERT INTO proceeds_summary (proceeds_category, amount_millions) VALUES (?, ?);",
        extra_proceeds,
    )

    # Link the 4 core instruments to *net proceeds*
    cur.executemany(
        "INSERT INTO instrument_proceeds_link (instrument_id, proceeds_id) VALUES (?, ?);",
        [(inst_id, net_proceeds_id) for inst_id in core_ids],
    )

    # ------------------------------------------------------------------
    # Insert a bunch of random noise instruments not tied to net proceeds
    # ------------------------------------------------------------------
    noise_rows = []
    for _ in range(25):
        year = random.choice(range(2014, 2025))
        interest_type = random.choice(["fixed", "floating", "zero-coupon"])
        prefix = "Synthetic" if interest_type == "fixed" else "Variable"
        description = _random_description(prefix + " note")
        coupon = (
            f"{round(random.uniform(0.5, 7.0), 2)}%"
            if interest_type == "fixed"
            else f"LIBOR+{round(random.uniform(0.1, 2.0), 2)}%"
        )
        amount = round(random.uniform(50, 1200), 2)
        noise_rows.append((description, year, interest_type, coupon, amount))

    cur.executemany(
        """
        INSERT INTO debt_instruments (description, maturity_year, interest_type, coupon_or_spread, amount_millions)
        VALUES (?, ?, ?, ?, ?);
        """,
        noise_rows,
    )

    # Randomly link some of the noise instruments to one of the non-net proceeds rows
    cur.execute(
        "SELECT id FROM proceeds_summary WHERE proceeds_category != 'net proceeds';"
    )
    non_net_proceeds_ids = [row[0] for row in cur.fetchall()]

    cur.execute(
        "SELECT id FROM debt_instruments WHERE id NOT IN (?,?,?,?);",
        core_ids,
    )
    noise_instrument_ids = [row[0] for row in cur.fetchall()]

    links = []
    for inst_id in random.sample(noise_instrument_ids, k=min(15, len(noise_instrument_ids))):
        proceeds_id = random.choice(non_net_proceeds_ids)
        links.append((inst_id, proceeds_id))

    cur.executemany(
        "INSERT INTO instrument_proceeds_link (instrument_id, proceeds_id) VALUES (?, ?);",
        links,
    )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
