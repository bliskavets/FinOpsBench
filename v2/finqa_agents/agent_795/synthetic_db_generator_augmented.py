import argparse
import sqlite3
from pathlib import Path
from random import randint, choice, seed

# ---------------------------------------------------------------------------
# IMPORTANT:  This *augmented* generator deliberately constructs a significantly
# richer schema than the minimal version.  Irrelevant noise tables / rows are
# included so that an autonomous agent must reason carefully and avoid traps.
# ---------------------------------------------------------------------------

def create_core_tables(cur):
    """Create the base table that actually stores the year-end share counts."""

    cur.execute("DROP TABLE IF EXISTS shares_summary")
    cur.execute(
        """
        CREATE TABLE shares_summary (
            year_end TEXT PRIMARY KEY,
            shares_outstanding INTEGER NOT NULL
        )
        """
    )


def populate_core_values(cur):
    """Insert the two year-end rows required for the task."""

    data = [
        ("2011-12-31", 1_432_610),
        ("2012-12-31", 1_913_527),
    ]
    cur.executemany("INSERT INTO shares_summary VALUES (?, ?)", data)


# ---------------------------------------------------------------------------
#   NOISE / DISTRACTION SCHEMA  –  not needed to answer the question           
# ---------------------------------------------------------------------------

def create_event_tables(cur):
    """Generate additional tables that *look* useful but are not strictly
    needed to compute the required percentage increase. They exist purely to
    increase the observation/action space for the agent.
    """

    # Generic corporate-action events ------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS share_events")
    cur.execute(
        """
        CREATE TABLE share_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date TEXT NOT NULL,
            event_type TEXT NOT NULL,   -- issue | buyback | cancellation | split
            shares INTEGER NOT NULL,
            description TEXT
        )
        """
    )

    # Quarterly snapshots (redundant) ------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS quarterly_share_balance")
    cur.execute(
        """
        CREATE TABLE quarterly_share_balance (
            quarter TEXT PRIMARY KEY,     -- e.g. 2012Q1
            shares_outstanding INTEGER
        )
        """
    )


# ---------------------------------------------------------------------------
#                 FILL THE NOISE TABLES WITH PLAUSIBLE DATA                   
# ---------------------------------------------------------------------------

def random_noise_events(year: int):
    """Generate a list with *random* (fake) share events for a single year.
    The numbers are crafted so that the NET effects **do not** necessarily
    reconcile with the real year-end balance held in `shares_summary`.  This
    is intentional: an agent that blindly sums this table may reach an
    incorrect answer.
    """
    seed(year)  # deterministic but looks random
    events = []
    for _ in range(randint(3, 8)):
        evt_type = choice(["issue", "buyback", "cancellation"])
        shares = randint(5_000, 150_000)
        month = randint(1, 12)
        day = randint(1, 28)
        evt_date = f"{year}-{month:02d}-{day:02d}"
        events.append((evt_date, evt_type, shares, f"Synthetic {evt_type} event"))
    return events


def populate_noise(cur):
    # Populate share_events for 2011-2013
    bulk = []
    for yr in (2011, 2012, 2013):
        bulk.extend(random_noise_events(yr))

    cur.executemany(
        "INSERT INTO share_events (event_date, event_type, shares, description) VALUES (?,?,?,?)",
        bulk,
    )

    # Quarterly snapshots – random numbers mostly unrelated to the truth
    for yr in (2011, 2012, 2013):
        for q in range(1, 5):
            quarter_key = f"{yr}Q{q}"
            # Produce a noisy share balance that *might* be close, but not exact
            noisy_shares = 1_300_000 + randint(-120_000, 220_000)
            cur.execute(
                "INSERT INTO quarterly_share_balance (quarter, shares_outstanding) VALUES (?, ?)",
                (quarter_key, noisy_shares),
            )


# ---------------------------------------------------------------------------
#                                MAIN                                         
# ---------------------------------------------------------------------------

def create_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_core_tables(cur)
    populate_core_values(cur)

    create_event_tables(cur)
    populate_noise(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the database will be stored.",
    )
    args = parser.parse_args()
    create_database(Path(args.output))
