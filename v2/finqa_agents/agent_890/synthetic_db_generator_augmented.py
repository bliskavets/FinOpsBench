import argparse
import sqlite3
import random
import datetime

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This *augmented* generator builds a noticeably more complex SQLite database
# than the minimal one created in `synthetic_db_generator.py` so that the path
# to the correct answer becomes longer (multi-hop) and noisier.  Nevertheless,
# the factual information that ultimately drives the calculation remains the
# same:
#     • fair value of all HEP common units  -> 53.5 MM USD
#     • number of HEP common units          -> 1,373,609
#     • properties & equipment book value   -> 29.9 MM USD
#
# The difference is that these three figures are now buried inside larger,
# realistic-looking tables together with a considerable amount of unrelated
# but plausible financial data that can easily distract a naïve agent.
# -----------------------------------------------------------------------------


# Helper ----------------------------------------------------------------------

def _today() -> str:
    """Return an ISO-8601 date string representing *today* (used for noise)."""
    return datetime.date.today().isoformat()


# Schema creation -------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create all tables required for the augmented environment."""

    # High-level valuations of assorted asset categories (fair values, EV, etc.)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS valuations (
            valuation_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_category   TEXT    NOT NULL,
            description      TEXT    NOT NULL,
            currency         TEXT    NOT NULL DEFAULT 'USD',
            amount           REAL    NOT NULL,          -- raw numeric amount
            unit_scale       TEXT    NOT NULL,          -- 'million', 'thousand', etc.
            as_of_date       TEXT    NOT NULL
        );
        """
    )

    # Detailed fixed-asset records for multiple business segments
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assets_detail (
            asset_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            segment          TEXT    NOT NULL,
            asset_type       TEXT    NOT NULL,
            description      TEXT    NOT NULL,
            book_value_mm    REAL    NOT NULL,          -- value in millions USD
            acquisition_date TEXT    NOT NULL,
            impairment_flag  INTEGER NOT NULL DEFAULT 0
        );
        """
    )

    # Equity unit registry capturing multiple share classes across years
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_units (
            registry_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            share_class      TEXT    NOT NULL,
            units_outstanding INTEGER NOT NULL,
            voting_rights    TEXT    NOT NULL,
            status           TEXT    NOT NULL,
            effective_date   TEXT    NOT NULL
        );
        """
    )

    # A table filled with irrelevant but finance-looking noise figures
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_kpis (
            kpi_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_quarter   TEXT    NOT NULL,
            kpi_name         TEXT    NOT NULL,
            kpi_value        REAL    NOT NULL,
            unit             TEXT    NOT NULL
        );
        """
    )

    conn.commit()


# Seed data -------------------------------------------------------------------

def insert_core_facts(conn: sqlite3.Connection) -> None:
    """Insert the *three* figures really needed for the task."""
    # 1. Fair value of ALL HEP common units (53.5 million USD)
    conn.execute(
        """
        INSERT INTO valuations (asset_category, description, currency, amount, unit_scale, as_of_date)
        VALUES (?, ?, 'USD', ?, 'million', ?);
        """,
        (
            'equity',
            'HEP common units – aggregate fair value',
            53.5,
            '2009-12-01',
        ),
    )

    # 2. Book value of properties & equipment of the Rio Grande discontinued op
    conn.execute(
        """
        INSERT INTO assets_detail (segment, asset_type, description, book_value_mm, acquisition_date)
        VALUES (?, ?, ?, ?, ?);
        """,
        (
            'Discontinued Operations',
            'P&E',
            'Rio Grande – properties & equipment, net',
            29.9,
            '1996-07-15',
        ),
    )

    # 3. Registry of outstanding HEP common units (1,373,609)
    conn.execute(
        """
        INSERT INTO equity_units (share_class, units_outstanding, voting_rights, status, effective_date)
        VALUES ('Common', ?, '1 vote / unit', 'active', '2009-12-01');
        """,
        (1_373_609,),
    )

    conn.commit()


def insert_noise_data(conn: sqlite3.Connection, seed: int = 42) -> None:
    """Populate the DB with a variety of *irrelevant* yet realistic data rows.

    The purpose of the noise is to enlarge the search space so that an agent
    must rely on good tool design rather than brute-force scans of the DB.
    """
    rnd = random.Random(seed)

    # --- additional valuations ------------------------------------------------
    dummy_categories = [
        ('debt', 'Senior notes due 2031'),
        ('debt', 'Revolving credit facility'),
        ('equity', 'Preferred units Series A'),
        ('equity', 'Treasury shares (at cost)'),
        ('intangible', 'Customer relationships – Refining'),
        ('intangible', 'Goodwill – Midstream Services'),
    ]
    for cat, desc in dummy_categories:
        amount = rnd.uniform(10, 750)  # random magnitude
        scale = rnd.choice(['million', 'thousand'])
        conn.execute(
            """
            INSERT INTO valuations (asset_category, description, currency, amount, unit_scale, as_of_date)
            VALUES (?, ?, 'USD', ?, ?, ?);
            """,
            (cat, desc, round(amount, 2), scale, _today()),
        )

    # --- additional asset details -------------------------------------------
    for i in range(15):
        segment = rnd.choice(['Refining', 'Retail', 'Marketing', 'Logistics'])
        asset_type = rnd.choice(['Pipeline', 'Terminal', 'Truck Rack', 'Storage Tank'])
        description = f"{segment} {asset_type} #{i}"
        book_value = rnd.uniform(1.0, 150.0)
        acq_dt = datetime.date(2000 + rnd.randint(0, 19), rnd.randint(1, 12), rnd.randint(1, 28)).isoformat()
        conn.execute(
            """
            INSERT INTO assets_detail (segment, asset_type, description, book_value_mm, acquisition_date, impairment_flag)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                segment,
                asset_type,
                description,
                round(book_value, 2),
                acq_dt,
                rnd.randint(0, 1),
            ),
        )

    # --- equity registry noise ----------------------------------------------
    # Historical snapshots and other classes
    snapshots = [
        ('Common', 1_360_000, '1 vote / unit', 'historical', '2008-12-01'),
        ('Preferred', 250_000, 'no vote', 'active', '2009-12-01'),
        ('Class B', 80_000, '0.5 vote / unit', 'active', '2009-12-01'),
    ]
    conn.executemany(
        """
        INSERT INTO equity_units (share_class, units_outstanding, voting_rights, status, effective_date)
        VALUES (?, ?, ?, ?, ?);
        """,
        snapshots,
    )

    # --- KPI noise -----------------------------------------------------------
    kpi_names = ['EBITDA', 'Net Debt', 'Cash Flow', 'CapEx', 'Throughput bpd']
    for q in ['Q1', 'Q2', 'Q3', 'Q4']:
        for name in kpi_names:
            value = rnd.uniform(5, 500)
            unit = rnd.choice(['million USD', 'thousand bpd'])
            conn.execute(
                """
                INSERT INTO quarterly_kpis (fiscal_quarter, kpi_name, kpi_value, unit)
                VALUES (?, ?, ?, ?);
                """,
                (f"2009-{q}", name, round(value, 2), unit),
            )

    conn.commit()


# Driver ----------------------------------------------------------------------

def build_database(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        insert_core_facts(conn)
        insert_noise_data(conn)


# CLI -------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)

    print(f"Augmented synthetic database successfully created at: {args.output}")
