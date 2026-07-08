import argparse
import sqlite3
from pathlib import Path
from datetime import datetime

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _iso(date_str: str) -> str:
    """Return YYYY-MM-DD string for a date given in 'Month DD YYYY' form."""
    # Example input: 'December 15 2015'
    dt = datetime.strptime(date_str, "%B %d %Y")
    return dt.strftime("%Y-%m-%d")

# ---------------------------------------------------------------------------
# Main DB-generation logic
# ---------------------------------------------------------------------------

def create_database(db_path: Path):
    """Create a richer synthetic SQLite database modelling Devon's senior notes."""

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Ensure idempotency
    cur.execute("DROP TABLE IF EXISTS debt_amounts")
    cur.execute("DROP TABLE IF EXISTS debt_instruments")

    # Core instrument metadata
    cur.execute(
        """
        CREATE TABLE debt_instruments (
            instrument_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            description     TEXT    NOT NULL,
            rate_type       TEXT    NOT NULL,   -- e.g. Floating, Fixed, Variable
            issue_date      TEXT    NOT NULL,   -- ISO-8601 dates as text
            maturity_date   TEXT    NOT NULL,
            currency        TEXT    NOT NULL    -- e.g. USD
        )
        """
    )

    # Monetary amounts separated to make joins necessary
    cur.execute(
        """
        CREATE TABLE debt_amounts (
            instrument_id           INTEGER PRIMARY KEY,
            principal_millions      REAL    NOT NULL,
            FOREIGN KEY(instrument_id) REFERENCES debt_instruments(instrument_id)
        )
        """
    )

    # -------------------------------------------------------------------
    # Populate the tables – both relevant and distracting rows
    # -------------------------------------------------------------------

    instruments = [
        # Relevant floating-rate notes
        ("Floating rate senior notes due December 15 2015", "Floating", _iso("December 15 2013"), _iso("December 15 2015"), "USD"),
        ("Floating rate senior notes due December 15 2016", "Floating", _iso("December 15 2013"), _iso("December 15 2016"), "USD"),

        # Distractors – same rate type but other dates
        ("Floating rate senior notes due June 15 2015", "Floating", _iso("June 15 2013"), _iso("June 15 2015"), "USD"),
        ("Floating rate senior notes due December 15 2017", "Floating", _iso("December 15 2014"), _iso("December 15 2017"), "USD"),

        # Fixed-rate notes mentioned in narrative
        ("1.20% fixed-rate note due December 15 2016", "Fixed", _iso("December 15 2013"), _iso("December 15 2016"), "USD"),
        ("2.25% fixed-rate note due December 15 2018", "Fixed", _iso("December 15 2013"), _iso("December 15 2018"), "USD"),

        # Completely unrelated debt – extra noise
        ("Variable-rate term loan for GeoSouthern acquisition", "Variable", _iso("December 20 2013"), _iso("June 30 2014"), "USD"),
    ]

    cur.executemany(
        """
        INSERT INTO debt_instruments (description, rate_type, issue_date, maturity_date, currency)
        VALUES (?, ?, ?, ?, ?)
        """,
        instruments,
    )

    # Query back the auto-generated IDs to build amounts mapping
    cur.execute("SELECT instrument_id, description FROM debt_instruments")
    id_map = {desc: iid for iid, desc in cur.fetchall()}

    amounts = [
        (id_map["Floating rate senior notes due December 15 2015"], 500.0),
        (id_map["Floating rate senior notes due December 15 2016"], 350.0),
        (id_map["Floating rate senior notes due June 15 2015"], 200.0),
        (id_map["Floating rate senior notes due December 15 2017"], 400.0),
        (id_map["1.20% fixed-rate note due December 15 2016"], 650.0),
        (id_map["2.25% fixed-rate note due December 15 2018"], 750.0),
        (id_map["Variable-rate term loan for GeoSouthern acquisition"], 2000.0),
    ]

    cur.executemany(
        "INSERT INTO debt_amounts (instrument_id, principal_millions) VALUES (?, ?)",
        amounts,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
