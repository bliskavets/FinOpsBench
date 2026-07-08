import argparse
import sqlite3
from pathlib import Path
import random
from datetime import datetime, timedelta


# ---------------------------
# Helper functions
# ---------------------------

def _generate_quarterly_breakdown(total_gain: int, total_loss: int):
    """Return a *deterministic* quarterly split of the annual gain & loss counts.

    * For the *canonical* (227 gain, 34 loss) pair, we keep the hand-crafted
      distribution that we used when designing the environment (because it
      looks nicely irregular).
    * For every other pair we create a simple but reproducible proportional
      allocation so that the assertion does not fail when we insert distractor
      years such as 2008.
    """

    # Special-case the canonical 2009 values so we keep the bespoke pattern
    if (total_gain, total_loss) == (227, 34):
        gain_q = [50, 60, 55, 62]  # sum -> 227
        loss_q = [10, 8, 7, 9]     # sum -> 34
    else:
        # Generic, deterministic proportional split
        base_gain = total_gain // 4
        rem_gain = total_gain % 4
        gain_q = [base_gain + (1 if i < rem_gain else 0) for i in range(4)]

        base_loss = total_loss // 4
        rem_loss = total_loss % 4
        loss_q = [base_loss + (1 if i < rem_loss else 0) for i in range(4)]

    # Safety check
    assert sum(gain_q) == total_gain, "Quarterly gain split does not sum to total."
    assert sum(loss_q) == total_loss, "Quarterly loss split does not sum to total."

    return list(zip([1, 2, 3, 4], gain_q, loss_q))


def _populate_quarterly_summary(cur, year: int, gain_days: int, loss_days: int):
    quarters = _generate_quarterly_breakdown(gain_days, loss_days)
    for q, g, l in quarters:
        cur.execute(
            """
            INSERT INTO quarterly_market_risk_summary (year, quarter, gain_days, loss_days)
            VALUES (?, ?, ?, ?);
            """,
            (year, q, g, l),
        )


def _generate_day_level_table(cur, year: int, gain_days: int, loss_days: int):
    """Populate *market_risk_daily* with pseudo-random day-level rows.

    This adds noise for the agent but is **not** needed by the reference plan.
    We deterministically generate the first `gain_days + loss_days` weekdays of
    the year, then shuffle them using the year as seed so that the DB build is
    reproducible.
    """

    start_date = datetime(year, 1, 1)
    trading_dates = []
    d = start_date
    while len(trading_dates) < (gain_days + loss_days):
        if d.weekday() < 5:  # Monday-Friday only
            trading_dates.append(d)
        d += timedelta(days=1)

    rng = random.Random(year)  # fixed seed ⇒ reproducible shuffle
    rng.shuffle(trading_dates)

    gain_dates = trading_dates[:gain_days]
    loss_dates = trading_dates[gain_days: gain_days + loss_days]

    # Insert gains
    for dt in gain_dates:
        cur.execute(
            """
            INSERT INTO market_risk_daily (trade_date, year, pnl_type, amount)
            VALUES (?, ?, 'gain', ?);
            """,
            (dt.strftime("%Y-%m-%d"), year, float(rng.uniform(1, 200))),
        )

    # Insert losses
    for dt in loss_dates:
        cur.execute(
            """
            INSERT INTO market_risk_daily (trade_date, year, pnl_type, amount)
            VALUES (?, ?, 'loss', ?);
            """,
            (dt.strftime("%Y-%m-%d"), year, -float(rng.uniform(1, 200))),
        )


def create_augmented_db(db_path: str):
    """Create a *larger* synthetic DB with quarterly and daily market-risk data."""

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------- Drop existing tables (idempotency) ------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS quarterly_market_risk_summary;
        DROP TABLE IF EXISTS market_risk_daily;
        """
    )

    # ---------- Create schema -------------------
    cur.execute(
        """
        CREATE TABLE quarterly_market_risk_summary (
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            gain_days INTEGER NOT NULL,
            loss_days INTEGER NOT NULL,
            PRIMARY KEY (year, quarter)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE market_risk_daily (
            trade_date TEXT PRIMARY KEY,
            year INTEGER NOT NULL,
            pnl_type TEXT NOT NULL CHECK(pnl_type IN ('gain', 'loss')),
            amount REAL NOT NULL
        );
        """
    )

    # ---------- Insert rows for 2009 (target year) -------------
    total_gain_2009 = 227
    total_loss_2009 = 34
    _populate_quarterly_summary(cur, 2009, total_gain_2009, total_loss_2009)
    _generate_day_level_table(cur, 2009, total_gain_2009, total_loss_2009)

    # ---------- Insert *distractor* data for 2008 --------------
    total_gain_2008 = 200
    total_loss_2008 = 61
    _populate_quarterly_summary(cur, 2008, total_gain_2008, total_loss_2008)
    _generate_day_level_table(cur, 2008, total_gain_2008, total_loss_2008)

    conn.commit()
    conn.close()


# ---------------------------
# CLI entry point
# ---------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance DB for the market-risk question."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored"
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
