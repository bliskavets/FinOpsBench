import argparse
import random
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py
Step-5 – Create a *richer* synthetic SQLite database that still contains
all the information needed to compute the 2015 loss on datacenter and
related legal fees, but hides it behind a more realistic schema and adds
plenty of distracting data.

Schema overview (relationships in brackets):

1. expenses
   - expense_id  (PK)
   - category    (UNIQUE)

2. yoy_changes
   - change_id   (PK)
   - expense_id  → expenses.expense_id
   - fiscal_year INTEGER   # the *later* year in the YoY pair
   - yoy_change_musd REAL  # signed number in million USD
   - pct_of_prev_year REAL # the YoY change expressed as % of previous year’s
                            total operating expenses (optional)

3. amortization_schedules
   - expense_id  → expenses.expense_id (PK)
   - years       INTEGER      # number of years over which the expense / loss
                              # is amortised
   - method      TEXT         # straight-line, declining, etc. (decorative)

4. operating_expenses   (noise + additional join possibility)
   - year        INTEGER (PK)
   - total_musd  REAL    # company-wide operating expenses for that year

5. random_metrics       (pure noise)
   - metric_id   (PK)
   - name        TEXT
   - year        INTEGER
   - value       REAL

The answer remains derivable by:
   a) look up the *expense_id* of the target category in `expenses`
   b) fetch *yoy_change_musd* for fiscal_year = 2016 from `yoy_changes`
   c) fetch *years* from `amortization_schedules`
   d) loss_2015 = abs(yoy_change) × years
"""

# ---------------------------------------------------------------------------
# Constants – immutable data used to seed the DB
# ---------------------------------------------------------------------------
TARGET_CATEGORY = "loss on datacenter and related legal fees"
TARGET_YOY_CHANGE = -28.6  # (2016 − 2015)
TARGET_AMORT_YEARS = 5

NOISE_CATEGORIES = [
    "professional fees and outside services",
    "foreign currency exchange rate fluctuation",
    "licensing and other fee agreements",
    "reorganization severance and retirement costs",
    "real estate taxes and fees",
    "other expenses net",
    "marketing and advertising",
    "travel and entertainment",
    "cloud services and hosting",
    "equipment depreciation"
]

# Years we want to prepopulate for operating expenses and noise YoY entries.
YEARS = list(range(2014, 2021))


def create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    cur.execute(
        """
        CREATE TABLE expenses (
            expense_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            category    TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yoy_changes (
            change_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id       INTEGER NOT NULL,
            fiscal_year      INTEGER NOT NULL,
            yoy_change_musd  REAL NOT NULL,
            pct_of_prev_year REAL,
            FOREIGN KEY (expense_id) REFERENCES expenses(expense_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE amortization_schedules (
            expense_id  INTEGER PRIMARY KEY,
            years       INTEGER NOT NULL,
            method      TEXT DEFAULT 'straight-line',
            FOREIGN KEY (expense_id) REFERENCES expenses(expense_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE operating_expenses (
            year        INTEGER PRIMARY KEY,
            total_musd  REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE random_metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT,
            year        INTEGER,
            value       REAL
        );
        """
    )

    con.commit()


def seed_expenses(con: sqlite3.Connection) -> dict[str, int]:
    """Insert expense categories and return mapping category → expense_id."""
    cur = con.cursor()

    all_cats = [TARGET_CATEGORY] + NOISE_CATEGORIES
    for cat in all_cats:
        cur.execute("INSERT INTO expenses (category) VALUES (?);", (cat,))

    con.commit()

    cur.execute("SELECT category, expense_id FROM expenses;")
    return {row[0]: row[1] for row in cur.fetchall()}


def seed_operating_expenses(con: sqlite3.Connection) -> None:
    cur = con.cursor()
    # Generate a made-up but smoothly growing op-ex curve (noise only)
    base = 1350.0  # million USD
    for idx, year in enumerate(YEARS):
        jitter = random.uniform(-20.0, 20.0)
        total = base + 40 * idx + jitter
        cur.execute(
            "INSERT INTO operating_expenses (year, total_musd) VALUES (?, ?);",
            (year, round(total, 1)),
        )
    con.commit()


def seed_yoy_changes(con: sqlite3.Connection, category_map: dict[str, int]) -> None:
    cur = con.cursor()

    # Insert the *target* YoY change first.
    cur.execute(
        """
        INSERT INTO yoy_changes (expense_id, fiscal_year, yoy_change_musd, pct_of_prev_year)
        VALUES (?, ?, ?, ?);
        """,
        (
            category_map[TARGET_CATEGORY],
            2016,  # YoY change between 2016 and 2015
            TARGET_YOY_CHANGE,
            2.0,  # 2 % of 2015 total operating expenses (per scenario text)
        ),
    )

    # Noise: generate random YoY changes for every other category & year.
    for cat in NOISE_CATEGORIES:
        eid = category_map[cat]
        for yr in YEARS[1:]:  # start from 2015 (YoY 2015 vs 2014) up to 2020
            # Skip 2016 for a couple of categories to make data sparse
            if cat.startswith("marketing") and yr == 2016:
                continue
            change = random.uniform(-15.0, 25.0)
            pct = round(change / 1400 * 100, 2)  # meaningless % just for noise
            cur.execute(
                "INSERT INTO yoy_changes (expense_id, fiscal_year, yoy_change_musd, pct_of_prev_year)"
                " VALUES (?, ?, ?, ?);",
                (eid, yr, round(change, 1), pct),
            )

    con.commit()


def seed_amortization(con: sqlite3.Connection, category_map: dict[str, int]) -> None:
    cur = con.cursor()

    # The target category – 5 year straight-line amortisation.
    cur.execute(
        "INSERT INTO amortization_schedules (expense_id, years, method) VALUES (?, ?, ?);",
        (category_map[TARGET_CATEGORY], TARGET_AMORT_YEARS, "straight-line"),
    )

    # Some categories have their own random amortisation policies to mislead.
    for cat in NOISE_CATEGORIES[:5]:  # first five only
        years = random.choice([2, 3, 4])
        method = random.choice(["straight-line", "declining", "sum-of-years-digits"])
        cur.execute(
            "INSERT INTO amortization_schedules (expense_id, years, method) VALUES (?, ?, ?);",
            (category_map[cat], years, method),
        )

    con.commit()


def seed_random_metrics(con: sqlite3.Connection) -> None:
    cur = con.cursor()
    metrics = ["customer_satisfaction", "page_views", "latency_ms", "carbon_emissions"]
    for name in metrics:
        for year in YEARS:
            value = random.uniform(10.0, 100.0)
            cur.execute(
                "INSERT INTO random_metrics (name, year, value) VALUES (?, ?, ?);",
                (name, year, round(value, 2)),
            )
    con.commit()


def build_database(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(str(db_path))
    try:
        create_schema(con)
        cat_map = seed_expenses(con)
        seed_operating_expenses(con)
        seed_yoy_changes(con, cat_map)
        seed_amortization(con, cat_map)
        seed_random_metrics(con)
    finally:
        con.close()


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB (complex version)")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be written")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
