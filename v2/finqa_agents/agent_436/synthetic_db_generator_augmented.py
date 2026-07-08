import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a *richer* SQLite database than the initial version.
The new schema deliberately splits the disclosure information across
multiple tables and adds distracting, immaterial rows so that answering
our target question requires a multi-hop reasoning process (plan_id →
latest year metrics → compute value).

Main tables
===========
1. plans
   - id                INTEGER PRIMARY KEY
   - category          TEXT                -- e.g. "equity compensation …"
   - approved_status   TEXT                -- "approved" / "not_approved"
   - description       TEXT                -- free-form (not critical)

2. plan_metrics
   - id                INTEGER PRIMARY KEY
   - plan_id           INTEGER            -- FK → plans.id
   - year              INTEGER            -- e.g. 2014
   - shares            INTEGER            -- column (a)
   - weighted_price    REAL               -- column (b)
   - securities_left   INTEGER            -- column (c)

A handful of extra *noise* plans and extra years are included so that an
agent must correctly identify the appropriate plan **and** the latest
metrics (2014) in order to obtain the correct answer (USD 151.0 million).
"""

def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS plans (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category        TEXT NOT NULL,
            approved_status TEXT NOT NULL CHECK(approved_status IN ('approved','not_approved')),
            description     TEXT
        );

        CREATE TABLE IF NOT EXISTS plan_metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id         INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            shares          INTEGER,             -- may be NULL for N/A
            weighted_price  REAL,
            securities_left INTEGER,
            FOREIGN KEY (plan_id) REFERENCES plans(id)
        );
        """
    )


def seed_data(cur: sqlite3.Cursor):
    # ------------------------------------------------------------------
    # 1. Insert plan categories (some relevant, some distractors)
    # ------------------------------------------------------------------
    plans: List[Tuple[str, str, str]] = [
        (
            "equity compensation plans approved by security holders",
            "approved",
            "Umbrella plan covering stock options & RSUs; shareholder approved."
        ),
        (
            "equity compensation plans not approved by security holders",
            "not_approved",
            "Legacy awards granted without shareholder approval."
        ),
        (
            "employee stock purchase plan (ESPP)",
            "approved",
            "Discounted share purchase for employees – irrelevant here."
        ),
        (
            "non-management directors stock incentive plan",
            "approved",
            "Equity awards for outside directors – noise row."
        ),
    ]

    cur.executemany(
        "INSERT INTO plans (category, approved_status, description) VALUES (?,?,?);",
        plans
    )

    # Map categories to generated IDs for convenience
    cur.execute("SELECT id, category FROM plans;")
    id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2. Insert yearly metrics
    # ------------------------------------------------------------------
    metrics_rows: List[Tuple[int, int, int, float, int]] = []

    # --- (A) TARGET PLAN: equity compensation plans approved by security holders
    plan_id_target = id_map["equity compensation plans approved by security holders"]
    metrics_rows += [
        (plan_id_target, 2013, 14_000_000, 8.50, 42_300_000),
        # YEAR WE CARE ABOUT → 2014
        (plan_id_target, 2014, 15_563_666, 9.70, 41_661_517),  # <- true disclosure
        (plan_id_target, 2015, 16_200_000, 10.10, 40_890_000),
    ]

    # --- (B) NOT APPROVED PLAN (mostly NULL or 0s) – red herring
    plan_id_unapproved = id_map["equity compensation plans not approved by security holders"]
    metrics_rows += [
        (plan_id_unapproved, 2014, None, None, None),
    ]

    # --- (C) Miscellaneous distractor plans
    esp_id = id_map["employee stock purchase plan (ESPP)"]
    directors_id = id_map["non-management directors stock incentive plan"]

    metrics_rows += [
        (esp_id, 2014, 2_500_000, 19.25, 12_181_214),
        (directors_id, 2014, 100_000, 0.00, 435_259),
    ]

    cur.executemany(
        """
        INSERT INTO plan_metrics (plan_id, year, shares, weighted_price, securities_left)
        VALUES (?,?,?,?,?);
        """,
        metrics_rows,
    )


def create_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    seed_data(cur)

    conn.commit()
    conn.close()


def main(output_path: str):
    out_p = Path(output_path)
    if out_p.parent != Path('.'):
        out_p.parent.mkdir(parents=True, exist_ok=True)
    create_database(out_p)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite database should be created"
    )
    args = parser.parse_args()
    main(args.output)
