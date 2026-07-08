import sqlite3
import argparse
import os
import random


def create_database(path: str):
    """Create an augmented synthetic finance database.

    The schema is intentionally richer than the minimal version so that an
    agent needs to navigate through multiple tables (and potentially many
    irrelevant rows) to locate the handful of facts that actually matter for
    the task at hand.
    """

    # If a database already exists at the given path, delete it so consecutive
    # runs start from a clean state.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Dimension table that lists all revenue‐generating segments
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    # ---------------------------------------------------------------------
    # 2. Fact table with reported revenue by segment and year
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE revenue (
            id                        INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id                INTEGER NOT NULL,
            year                      INTEGER NOT NULL,
            reported_amount_millions  INTEGER NOT NULL,
            FOREIGN KEY (segment_id)  REFERENCES segments (id)
        )
        """
    )

    # ---------------------------------------------------------------------
    # 3. Adjustments table that stores one-off items (both positive and
    #    negative).  These may be of various *types* (e.g. special_gain,
    #    elimination, currency_effect) to add distractors for the agent.
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE adjustments (
            id                       INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id               INTEGER,                 -- nullable → some gains are corporate-level
            year                     INTEGER NOT NULL,
            type                     TEXT NOT NULL,
            description              TEXT NOT NULL,
            amount_millions          INTEGER NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments (id)
        )
        """
    )

    # ---------------------------------------------------------------------
    # Insert master data (segments)
    # ---------------------------------------------------------------------
    segment_names = [
        "Treasury Services",
        "Investor Services",
        "Institutional Trust Services",
        "Other",
    ]

    for name in segment_names:
        cur.execute("INSERT INTO segments (name) VALUES (?)", (name,))

    conn.commit()

    # Create a mapping (name → id) for later inserts
    cur.execute("SELECT id, name FROM segments")
    segment_id_of = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert the **true** 2003 reported revenue numbers (these mirror the
    # values inside the real table but are *not* aggregated — forcing an
    # agent to sum them).
    # ------------------------------------------------------------------
    revenue_2003 = {
        "Treasury Services": 1927,
        "Investor Services": 1449,
        "Institutional Trust Services": 928,
        "Other": -312,  # footnote (a) related eliminations already baked in
    }

    for segment, amount in revenue_2003.items():
        cur.execute(
            "INSERT INTO revenue (segment_id, year, reported_amount_millions) VALUES (?, 2003, ?)",
            (segment_id_of[segment], amount),
        )

    # --------------------------------------------------------------
    # Insert *additional* revenue rows for other years to create noise
    # --------------------------------------------------------------
    for year in (2002, 2004, 2005):
        for segment in segment_names:
            # Generate synthetic but plausible magnitudes.  "Other" tends to be
            # negative or small.
            base = random.randint(800, 2000)
            if segment == "Other":
                base = -random.randint(200, 500)
            cur.execute(
                "INSERT INTO revenue (segment_id, year, reported_amount_millions) VALUES (?, ?, ?)",
                (segment_id_of[segment], year, base),
            )

    # -----------------------------------------------------------------
    # Insert ADJUSTMENTS
    # -----------------------------------------------------------------

    # --- The *relevant* special gain for 2003 (deliberately split in two) ---
    cur.execute(
        """INSERT INTO adjustments (segment_id, year, type, description, amount_millions)
            VALUES (?, 2003, 'special_gain',
                   'Gain on sale of nonstrategic business – allocation to Institutional Trust Services',
                   1)
        """,
        (segment_id_of["Institutional Trust Services"],),
    )

    cur.execute(
        """INSERT INTO adjustments (segment_id, year, type, description, amount_millions)
            VALUES (?, 2003, 'special_gain',
                   'Gain on sale of nonstrategic business – allocation to Other',
                   40)
        """,
        (segment_id_of["Other"],),
    )

    # --- Distractor adjustments for 2003 (should *not* be deducted) ---
    cur.execute(
        """INSERT INTO adjustments (segment_id, year, type, description, amount_millions)
            VALUES (?, 2003, 'elimination',
                   'Elimination of revenue related to shared activities with Chase Middle Market',
                   -347)
        """,
        (segment_id_of["Other"],),
    )

    cur.execute(
        """INSERT INTO adjustments (segment_id, year, type, description, amount_millions)
            VALUES (NULL, 2003, 'currency_effect',
                   'FX translation benefit due to weaker USD',
                   25)
        """
    )

    # --- More distractor adjustments for other years ---
    cur.execute(
        """INSERT INTO adjustments (segment_id, year, type, description, amount_millions)
            VALUES (?, 2002, 'special_gain', 'Legacy system migration benefit', 30)
        """,
        (segment_id_of["Treasury Services"],),
    )

    cur.execute(
        """INSERT INTO adjustments (segment_id, year, type, description, amount_millions)
            VALUES (?, 2004, 'impairment', 'Goodwill write-down following regulatory change', -120)
        """,
        (segment_id_of["Investor Services"],),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be generated",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
