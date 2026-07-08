import argparse
import os
import random
import sqlite3
from datetime import datetime


# ---------------------------------------------------------------------------
# Synthetic, *augmented* financial database generator.
# ---------------------------------------------------------------------------
# Compared with the minimal DB produced in step-2, this version introduces a
# star-schema-like layout and plenty of extra (irrelevant) data so that the
# reasoning path becomes longer and more error-prone for the agent.
#
#  • Dimension table "markets" enumerates the geographic markets the cruise
#    company tracks (north America, global, Europe, …).
#  • Fact table "berth_supply" stores the weighted-average supply of berths
#    **and** a handful of red-herring metrics for assorted markets and years.
#
# The correct answer (the 2005 weighted-average berth supply figures for the
# GLOBAL and NORTH AMERICA markets) is still present and unchanged, but it is
# now buried among a large amount of unrelated facts.
# ---------------------------------------------------------------------------


_MARKETS = [
    (1, "global"),
    (2, "north_america"),
    # Distractor markets -----------------------------------------------------
    (3, "europe"),
    (4, "asia"),
    (5, "latin_america"),
    (6, "oceania"),
]

# Ground-truth berth-supply numbers needed for the task (metric = TARGET).
_CORE_BERTH_SUPPLY = {
    2004: {"global": 265_000, "north_america": 207_000},
    2005: {"global": 282_000, "north_america": 216_000},
    2006: {"global": 299_000, "north_america": 227_000},
    2007: {"global": 323_000, "north_america": 242_000},
    2008: {"global": 345_000, "north_america": 254_000},
}

# Years for which we will generate *distractor* rows.  We deliberately go well
# beyond the 2004-2008 range so that naïve agents cannot simply pull the first
# match they see.
_DISTRACTOR_YEARS = list(range(1995, datetime.utcnow().year + 1))

# Additional (irrelevant) metrics.  Only rows where metric == "TARGET" are
# useful for the task.
_METRICS = [
    "TARGET",  # the one and only metric that matters
    "total_passengers",
    "berth_turnover_ratio",
    "average_cabin_size_sqft",
]


def _rng():
    """Return a pre-seeded RNG so that the generated DB is deterministic."""
    return random.Random(42)


def create_augmented_database(db_path: str):
    # Remove any pre-existing database so that the script is idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema definition
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE markets (
            market_id   INTEGER PRIMARY KEY,
            market_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE berth_supply (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            year       INTEGER NOT NULL,
            market_id  INTEGER NOT NULL,
            metric     TEXT NOT NULL,
            supply     INTEGER NOT NULL,
            FOREIGN KEY (market_id) REFERENCES markets(market_id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate dimension table
    # ---------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO markets (market_id, market_name) VALUES (?, ?);", _MARKETS
    )

    # ---------------------------------------------------------------------
    # Insert the *true* berth-supply facts that will be needed by the agent
    # ---------------------------------------------------------------------
    for year, markets in _CORE_BERTH_SUPPLY.items():
        for market_name, supply in markets.items():
            market_id = next(m_id for m_id, n in _MARKETS if n == market_name)
            cur.execute(
                """
                INSERT INTO berth_supply (year, market_id, metric, supply)
                VALUES (?, ?, 'TARGET', ?);
                """,
                (year, market_id, supply),
            )

    # ---------------------------------------------------------------------
    # Generate a *lot* of distractor rows so that the agent’s search space is
    # large.  None of those rows are relevant to the correct answer.
    # ---------------------------------------------------------------------
    rng = _rng()
    bulk_rows = []
    for year in _DISTRACTOR_YEARS:
        for market_id, market_name in _MARKETS:
            # Skip years/markets that already have a TARGET row so that we do
            # not accidentally overwrite the ground-truth data.
            if year in _CORE_BERTH_SUPPLY and market_name in _CORE_BERTH_SUPPLY[year]:
                continue

            # Generate one row for each distractor metric
            for metric in _METRICS[1:]:  # exclude "TARGET"
                bogus_value = rng.randint(50_000, 500_000)
                bulk_rows.append((year, market_id, metric, bogus_value))

    cur.executemany(
        """
        INSERT INTO berth_supply (year, market_id, metric, supply)
        VALUES (?, ?, ?, ?);
        """,
        bulk_rows,
    )

    # Finalise and close
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
