import argparse
import sqlite3
from pathlib import Path
from random import uniform, choice, seed

"""Synthetic DB generator – AUGMENTED VERSION (step 5)

In the *initial* environment a single table with two rows was enough to answer
our question.  To make the environment harder for an agent we now model the
cash positions **per individual subsidiary**, split meta-information into a
separate table, and add plenty of distractors (extra subsidiaries, extra
currencies, extra dates, etc.).

The information *relevant* for the final answer is hidden among those
irrelevancies.  In particular, an agent has to:
    1. identify which subsidiaries are **foreign** (country ≠ "US"),
    2. additionally filter them to those whose cash is denominated in **USD**,
    3. aggregate their cash balances for the requested dates,
    4. finally compute the numerical change.

Schema
------
subsidiaries
    id              INTEGER  PRIMARY KEY
    name            TEXT     – a made-up subsidiary name
    country_code    TEXT     – ISO-3166 alpha-2 (e.g. "US", "CN")
    cash_currency   TEXT     – currency in which its cash is denominated

cash_positions
    id              INTEGER  PRIMARY KEY
    subsidiary_id   INTEGER  – FK → subsidiaries.id
    as_of_date      TEXT     – ISO date: YYYY-MM-DD
    amount_billions REAL     – cash amount *in billions of USD*

Note: even when cash_currency is not "USD" the *amount* column is still stored
in the parent-company reporting currency (USD).  The non-USD currency flag is
only used as a distractor for the agent.
"""

# ---------------------------------------------------------------------------
# Hard-coded constants derived from the narrative
# ---------------------------------------------------------------------------
DATE_2007 = "2007-09-29"
DATE_2006 = "2006-09-30"

# The *true* aggregated foreign-&-USD numbers must match 6.5 b and 4.1 b.
TRUE_TOTAL_2007 = 6.5
TRUE_TOTAL_2006 = 4.1

# We will distribute those totals across three foreign USD subsidiaries.
TRUE_SUBS = {
    "Sino Ops Ltd":        {DATE_2007: 2.4, DATE_2006: 1.7, "country": "CN"},
    "Brit Services PLC":   {DATE_2007: 1.8, DATE_2006: 1.3, "country": "GB"},
    "Nippon Tech GK":      {DATE_2007: 2.3, DATE_2006: 1.1, "country": "JP"},
}

# Domestic subsidiaries (USD) – distractors
DOMESTIC_SUBS = {
    "US Retail Inc":       {DATE_2007: 5.0, DATE_2006: 4.4, "country": "US"},
    "Headquarters LLC":    {DATE_2007: 3.0, DATE_2006: 2.5, "country": "US"},
}

# Foreign NON-USD subsidiaries – distractors (currency == EUR, JPY, etc.)
FOREIGN_NONUSD = {
    "Euro Logistics GmbH": {DATE_2007: 0.7, DATE_2006: 0.6, "country": "DE", "currency": "EUR"},
    "Aussie Mining Pty":   {DATE_2007: 0.2, DATE_2006: 0.3, "country": "AU", "currency": "AUD"},
}

# Utility – create extra irrelevant historical dates so that the DB is larger.
EXTRA_DATES = [
    "2005-09-24",
    "2008-09-27",
]

seed(42)  # deterministic fake data for repeatability


def _insert_sub(cur, sub_id, name, country_code, currency):
    cur.execute(
        "INSERT INTO subsidiaries (id, name, country_code, cash_currency) VALUES (?,?,?,?)",
        (sub_id, name, country_code, currency),
    )


def _insert_position(cur, subsidiary_id, date_iso, amount):
    cur.execute(
        "INSERT INTO cash_positions (subsidiary_id, as_of_date, amount_billions) VALUES (?,?,?)",
        (subsidiary_id, date_iso, amount),
    )


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE subsidiaries (
            id            INTEGER PRIMARY KEY,
            name          TEXT NOT NULL,
            country_code  TEXT NOT NULL,
            cash_currency TEXT NOT NULL
        );

        CREATE TABLE cash_positions (
            id              INTEGER PRIMARY KEY,
            subsidiary_id   INTEGER NOT NULL,
            as_of_date      TEXT NOT NULL,
            amount_billions REAL NOT NULL,
            FOREIGN KEY(subsidiary_id) REFERENCES subsidiaries(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Data – FIRST the three *true* foreign-USD subsidiaries
    # ---------------------------------------------------------------------
    next_id = 1
    for name, data in TRUE_SUBS.items():
        _insert_sub(cur, next_id, name, data["country"], "USD")
        for d, amt in [(DATE_2007, data[DATE_2007]), (DATE_2006, data[DATE_2006])]:
            _insert_position(cur, next_id, d, amt)
        # also random values for extra dates
        for extra in EXTRA_DATES:
            fake_amt = round(uniform(0.5, 3.0), 2)
            _insert_position(cur, next_id, extra, fake_amt)
        next_id += 1

    # Domestic subsidiaries -------------------------------------------------
    for name, data in DOMESTIC_SUBS.items():
        _insert_sub(cur, next_id, name, data["country"], "USD")
        for d, amt in [(DATE_2007, data[DATE_2007]), (DATE_2006, data[DATE_2006])]:
            _insert_position(cur, next_id, d, amt)
        for extra in EXTRA_DATES:
            fake_amt = round(uniform(1.0, 6.0), 2)
            _insert_position(cur, next_id, extra, fake_amt)
        next_id += 1

    # Foreign NON-USD subsidiaries -----------------------------------------
    for name, data in FOREIGN_NONUSD.items():
        currency = data.get("currency", "EUR")  # default fallback
        _insert_sub(cur, next_id, name, data["country"], currency)
        for d, amt in [(DATE_2007, data[DATE_2007]), (DATE_2006, data[DATE_2006])]:
            _insert_position(cur, next_id, d, amt)
        for extra in EXTRA_DATES:
            fake_amt = round(uniform(0.3, 2.0), 2)
            _insert_position(cur, next_id, extra, fake_amt)
        next_id += 1

    # A bunch of completely irrelevant extra subsidiaries to enlarge search
    countries = ["CA", "BR", "IN", "ZA", "FR"]
    for _ in range(10):
        name = f"Misc Co {_+1}"
        country = choice(countries)
        currency = choice(["USD", "EUR", "CAD", "BRL", "INR"])
        _insert_sub(cur, next_id, name, country, currency)
        for d in [DATE_2007, DATE_2006] + EXTRA_DATES:
            fake_amt = round(uniform(0.1, 4.0), 2)
            _insert_position(cur, next_id, d, fake_amt)
        next_id += 1

    conn.commit()
    conn.close()

    print(f"[augmented] Synthetic DB created at: {db_path}")


if __name__ == "__main__":
    main()
