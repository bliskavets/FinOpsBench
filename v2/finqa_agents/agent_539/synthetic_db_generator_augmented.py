import argparse
import random
import sqlite3
from pathlib import Path

###############################################################################
# synthetic_db_generator_augmented.py                                          
# --------------------------------------------------------------------------- #
# This **augmented** generator produces a noticeably more complex SQLite data #
# base than the initial version.  The goal is to lengthen the reasoning path  #
# an agent has to follow while still making the target answer reachable.      #
#                                                                             #
# Schema (high-level overview):                                                #
#   1. metrics ----------------------------------------------------------------#
#        id        INTEGER  PK AUTOINCREMENT                                   #
#        name      TEXT     UNIQUE NOT NULL (e.g., "net reserves")            #
#        category  TEXT     OPTIONAL  (e.g., "reserve", "exposure", …)        #
#                                                                             #
#   2. reserve_values ---------------------------------------------------------#
#        id         INTEGER  PK AUTOINCREMENT                                  #
#        metric_id  INTEGER  FK -> metrics(id)                                 #
#        year       INTEGER  NOT NULL                                          #
#        amount     REAL     NOT NULL   (stored in USD millions)               #
#        source     TEXT     OPTIONAL  ("10-K", "internal-model", …)          #
#                                                                             #
#   3. auxiliary tables (irrelevant for the correct answer, serve as decoys):  #
#        • cedent_profiles                                                     #
#        • claim_counts                                                        #
#                                                                             #
# Only tables (1) and (2) are *needed* to solve the task, but the additional   #
# ones increase the potential distraction surface for an LLM-based agent.     #
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL,
            category  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reserve_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL REFERENCES metrics(id) ON DELETE CASCADE,
            year       INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            source     TEXT    DEFAULT 'synthetic'
        );
        """
    )

    # Two purely decorative / decoy tables -----------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cedent_profiles (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            cedent_name   TEXT,
            risk_rating   TEXT,
            last_review   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS claim_counts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id     INTEGER,
            year          INTEGER,
            open_claims   INTEGER,
            closed_claims INTEGER,
            FOREIGN KEY(metric_id) REFERENCES metrics(id) ON DELETE CASCADE
        );
        """
    )

    conn.commit()


def insert_metrics(conn: sqlite3.Connection) -> dict[str, int]:
    """Insert the set of metric names we care about **plus** distractors.  
    Returns a mapping {metric_name -> id}."""
    metric_names = [
        # Metrics that matter for the answer -------------------------------
        "incurred but not reported reserves",
        "net reserves",
        # Additional real metrics from the source table --------------------
        "case reserves reported by ceding companies",
        "gross reserves",
        "reinsurance receivable",
        # Distractor / decoy metrics ---------------------------------------
        "fictitious runoff reserves",
        "combined ratio target reserve",
        "latent injury macro reserve proxy",
    ]

    cur = conn.cursor()
    mapping: dict[str, int] = {}
    for name in metric_names:
        cur.execute("INSERT OR IGNORE INTO metrics (name, category) VALUES (?, 'reserve');", (name,))
        cur.execute("SELECT id FROM metrics WHERE name = ?;", (name,))
        mapping[name] = cur.fetchone()[0]
    conn.commit()
    return mapping


def insert_reserve_values(conn: sqlite3.Connection, metric_map: dict[str, int]) -> None:
    """Populate reserve_values with both essential and noise data."""
    cur = conn.cursor()

    # Ground-truth figures (in USD millions) taken from the scenario table ----
    essential_rows = [
        # (metric, year, amount)
        ("incurred but not reported reserves", 2012, 177.1),
        ("incurred but not reported reserves", 2011, 210.9),
        ("incurred but not reported reserves", 2010, 264.4),
        ("net reserves", 2012, 425.7),
        ("net reserves", 2011, 480.2),
        ("net reserves", 2010, 532.9),
    ]

    for metric, yr, amt in essential_rows:
        cur.execute(
            """
            INSERT INTO reserve_values (metric_id, year, amount, source)
            VALUES (?, ?, ?, '10-K');
            """,
            (metric_map[metric], yr, amt),
        )

    # ---------------------------------------------------------------------
    # Generate *decoy* data: more years, more metrics, random-ish amounts.  
    # This enlarges the search space without affecting the correct answer.  
    # ---------------------------------------------------------------------
    random.seed(42)
    extra_years = list(range(2005, 2016))
    for m_name in metric_map.keys():
        for yr in extra_years:
            # Skip years we already inserted for the essential rows ----------
            if (m_name, yr) in {(x[0], x[1]) for x in essential_rows}:
                continue
            # Create semi-plausible distractor amounts -----------------------
            base = random.uniform(50, 600)
            noise = random.uniform(-30, 30)
            amount = round(base + noise, 1)
            cur.execute(
                """
                INSERT INTO reserve_values (metric_id, year, amount)
                VALUES (?, ?, ?);
                """,
                (metric_map[m_name], yr, amount),
            )

    conn.commit()


def populate_decoy_tables(conn: sqlite3.Connection) -> None:
    """Fill auxiliary tables with irrelevant—but realistic looking—data."""
    cur = conn.cursor()

    # cedent_profiles -------------------------------------------------------
    cedents = [
        ("Alpha Re", "A", "2023-08-15"),
        ("Beta Mutual", "BBB", "2022-11-03"),
        ("Gamma Assurance", "AA-", "2023-01-27"),
    ]
    cur.executemany(
        "INSERT INTO cedent_profiles (cedent_name, risk_rating, last_review) VALUES (?,?,?);",
        cedents,
    )

    # claim_counts ----------------------------------------------------------
    cur.execute("SELECT id FROM metrics;")
    metric_ids = [row[0] for row in cur.fetchall()]
    for metric_id in metric_ids:
        for yr in range(2009, 2014):
            open_claims = random.randint(5, 50)
            closed_claims = random.randint(10, 75)
            cur.execute(
                """
                INSERT INTO claim_counts (metric_id, year, open_claims, closed_claims)
                VALUES (?, ?, ?, ?);
                """,
                (metric_id, yr, open_claims, closed_claims),
            )

    conn.commit()


def build_database(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # Ensure a clean build every time

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        metric_map = insert_metrics(conn)
        insert_reserve_values(conn, metric_map)
        populate_decoy_tables(conn)


###############################################################################
# Entry-point -----------------------------------------------------------------
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
