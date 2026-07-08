import argparse
import os
import sqlite3
from pathlib import Path


def create_augmented_database(db_path: str):
    """Create a more elaborate SQLite database that still contains the
    information required to answer the question but also introduces
    additional, potentially-distracting tables / rows so that a reasoning
    agent must choose the right path.
    """

    # ------------------------------------------------------------------
    # If a DB already exists at the path, remove it so that the generation
    # is idempotent.
    # ------------------------------------------------------------------
    db_file = Path(db_path)
    if db_file.exists():
        db_file.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Reference / dimension tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE award_types (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE award_status (
            id     INTEGER PRIMARY KEY,
            status TEXT UNIQUE NOT NULL
        );
        """
    )

    # Populate the dimension tables.
    award_type_rows = [
        (1, "restricted_stock", "Time-based restricted stock awards"),
        (2, "performance_award", "Performance–condition stock awards"),
        (3, "stock_option", "Employee stock options"),
    ]
    cur.executemany("INSERT INTO award_types VALUES (?,?,?);", award_type_rows)

    status_rows = [
        (1, "unvested"),
        (2, "vested"),
        (3, "forfeited"),
    ]
    cur.executemany("INSERT INTO award_status VALUES (?,?);", status_rows)

    # ------------------------------------------------------------------
    # Fact tables that hold the actual yearly metrics.
    #   • awards_summary …… count of awards per (year, type, status)
    #   • fair_values ……   weighted-avg grant-date fair value per (year, type, status)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE awards_summary (
            year_end        INTEGER NOT NULL,
            award_type_id   INTEGER NOT NULL,
            status_id       INTEGER NOT NULL,
            count           INTEGER NOT NULL,
            PRIMARY KEY (year_end, award_type_id, status_id),
            FOREIGN KEY (award_type_id) REFERENCES award_types(id),
            FOREIGN KEY (status_id)  REFERENCES award_status(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fair_values (
            year_end        INTEGER NOT NULL,
            award_type_id   INTEGER NOT NULL,
            status_id       INTEGER NOT NULL,
            weighted_avg_fair_val REAL NOT NULL,
            PRIMARY KEY (year_end, award_type_id, status_id),
            FOREIGN KEY (award_type_id) REFERENCES award_types(id),
            FOREIGN KEY (status_id)  REFERENCES award_status(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert the true data needed for the answer
    # ------------------------------------------------------------------
    TRUE_DATA = {
        "year_end": 2009,
        "award_type_id": 1,    # restricted_stock
        "status_id": 1,        # unvested
        "count": 1_441_499,
        "weighted_avg_fair_val": 44.89,
    }

    cur.execute(
        "INSERT INTO awards_summary VALUES (?,?,?,?);",
        (
            TRUE_DATA["year_end"],
            TRUE_DATA["award_type_id"],
            TRUE_DATA["status_id"],
            TRUE_DATA["count"],
        ),
    )

    cur.execute(
        "INSERT INTO fair_values VALUES (?,?,?,?);",
        (
            TRUE_DATA["year_end"],
            TRUE_DATA["award_type_id"],
            TRUE_DATA["status_id"],
            TRUE_DATA["weighted_avg_fair_val"],
        ),
    )

    # ------------------------------------------------------------------
    # Additional, irrelevant (distractor) data
    # ------------------------------------------------------------------
    extra_awards = [
        # year, award_type_id, status_id, count
        (2009, 2, 1, 350_000),   # performance awards unvested
        (2009, 2, 2, 120_000),   # performance awards vested
        (2009, 3, 1, 2_500_000), # stock options unvested
        (2008, 1, 1, 2_049_255),
        (2008, 1, 2, 762_466),
        (2007, 1, 1, 1_750_000),
        (2007, 3, 3, 50_000),
    ]
    cur.executemany("INSERT INTO awards_summary VALUES (?,?,?,?);", extra_awards)

    extra_fair_vals = [
        # year, award_type_id, status_id, fair value
        (2009, 2, 1, 32.15),
        (2009, 2, 2, 40.00),
        (2009, 3, 1, 15.00),
        (2008, 1, 1, 47.72),
        (2008, 1, 2, 46.03),
        (2007, 1, 1, 39.87),
        (2007, 3, 3, 12.50),
    ]
    cur.executemany("INSERT INTO fair_values VALUES (?,?,?,?);", extra_fair_vals)

    # ------------------------------------------------------------------
    # Commit & close
    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be created",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
