import argparse
import os
import sqlite3
import random

# ---------------------------------------------------------------------------
# Synthetic data that MATTERS for the task (taken from the disclosure table)
# ---------------------------------------------------------------------------
CORE_DATA = {
    "bank":        {"2011": 35066, "2012": 38280, "2013": 8013, "2014": 7620, "2015": 6380, "thereafter": 17875},
    "non-bank":    {"2011": 15213, "2012": 25950, "2013": 7858, "2014": 5187, "2015": 3416, "thereafter": 18381},
    "parent company": {"2011": 21194, "2012": 30004, "2013": 21348, "2014": 19096, "2015": 12131, "thereafter": 88171},
    "total":       {"2011": 71473, "2012": 94234, "2013": 37219, "2014": 31903, "2015": 21927, "thereafter": 124427},
}

# Additional entities & periods that are IRRELEVANT (noise)
EXTRA_ENTITIES = [
    "broker-dealer",
    "asset management",
    "treasury",
    "insurance underwriting",
]

EXTRA_PERIODS = ["2009", "2010", "2016", "2017"]

random.seed(42)  # for reproducibility of the noise


def create_schema(cur):
    """Create tables for the augmented synthetic finance DB."""
    cur.executescript(
        """
        CREATE TABLE entities (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE periods (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            label   TEXT UNIQUE NOT NULL   -- e.g., '2011', 'thereafter'
        );

        /* Core obligations of entities for each period */
        CREATE TABLE obligations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id   INTEGER NOT NULL,
            period_id   INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            FOREIGN KEY (entity_id) REFERENCES entities(id),
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );

        /* Completely unrelated metrics to mislead an agent */
        CREATE TABLE unrelated_metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT NOT NULL,
            entity_id   INTEGER,
            period_id   INTEGER,
            value       REAL,
            FOREIGN KEY (entity_id) REFERENCES entities(id),
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );
        """
    )


def populate_reference_data(cur):
    """Insert CORE_DATA, extra entities, and extra periods into the schema."""
    # 1. Insert all entities (core + extras)
    all_entities = list(CORE_DATA.keys()) + EXTRA_ENTITIES
    for ent in all_entities:
        cur.execute("INSERT OR IGNORE INTO entities (name) VALUES (?)", (ent.lower(),))

    # 2. Insert all periods we will use: from CORE_DATA plus extras
    core_periods = set()
    for period_dict in CORE_DATA.values():
        core_periods.update(period_dict.keys())
    for p in list(core_periods) + EXTRA_PERIODS:
        cur.execute("INSERT OR IGNORE INTO periods (label) VALUES (?)", (p,))

    # Helper maps for FK look-ups
    cur.execute("SELECT id, name FROM entities")
    entity_map = {name: _id for _id, name in cur.fetchall()}
    cur.execute("SELECT id, label FROM periods")
    period_map = {label: _id for _id, label in cur.fetchall()}

    # 3. Insert the core obligation rows that are actually needed for the task
    for ent, period_dict in CORE_DATA.items():
        for period, amount in period_dict.items():
            cur.execute(
                """INSERT INTO obligations (entity_id, period_id, amount)
                    VALUES (?, ?, ?)""",
                (entity_map[ent], period_map[period], amount),
            )

    # 4. Insert noisy obligations for extra entities / periods
    for ent in EXTRA_ENTITIES:
        for period in core_periods.union(EXTRA_PERIODS):
            noisy_amount = random.randint(1000, 50000)
            cur.execute(
                "INSERT INTO obligations (entity_id, period_id, amount) VALUES (?, ?, ?)",
                (entity_map[ent], period_map[period], noisy_amount),
            )

    # 5. Populate unrelated_metrics with completely irrelevant data
    metric_names = [
        "risk_weighted_assets",
        "avg_notional_swaps",
        "num_employees",
        "operating_margin",
    ]
    for ent in all_entities:
        for period in core_periods.union(EXTRA_PERIODS):
            metric = random.choice(metric_names)
            value = random.uniform(0, 1000)
            cur.execute(
                "INSERT INTO unrelated_metrics (metric_name, entity_id, period_id, value) VALUES (?, ?, ?, ?)",
                (
                    metric,
                    entity_map[ent],
                    period_map[period],
                    value,
                ),
            )


def create_db(db_path: str):
    """Create and populate the augmented synthetic finance database."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_reference_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance sqlite database with extra noise."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
