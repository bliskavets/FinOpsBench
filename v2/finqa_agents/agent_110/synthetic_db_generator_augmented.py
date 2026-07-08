import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a more complex SQLite database than the minimal one produced in the
basic environment.  The objective is to keep the information required to
answer the question *reachable* while surrounding it with extra structure and
potential distractors that can mis-lead naïve agents.

High-level design
=================
1.  entities                – Each legal entity / subsidiary of AES that may
                              have its own unrecognised-tax-benefit balance.
2.  unrecognized_tax_detail – Year-end balances **per entity** (one row per
                              entity & year).
3.  segments                – Completely unrelated table (distractor).
4.  fx_rates                – Another distractor table.

Only the consolidated entity (named "AES Consolidated") actually answers the
question.  The agent therefore has to:
    • identify which entity/ies represent the consolidated view;
    • obtain their year-end balances for 2015 and 2016;
    • compute the net change.

Because balances for other, non-consolidated entities are also present, a
simple aggregation over *all* rows would yield an incorrect answer, forcing
the agent to filter correctly.
"""

def create_schema(cur: sqlite3.Cursor):
    # 1. entities table --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS entities (
            entity_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            is_consolidated INTEGER NOT NULL DEFAULT 0   -- 1 = true, 0 = false
        );
        """
    )

    # 2. unrecognized_tax_detail ----------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unrecognized_tax_detail (
            year INTEGER NOT NULL,
            entity_id INTEGER NOT NULL,
            balance_dec_31_million INTEGER NOT NULL,
            CONSTRAINT pk_detail PRIMARY KEY (year, entity_id),
            FOREIGN KEY(entity_id) REFERENCES entities(entity_id)
        );
        """
    )

    # 3. Unrelated distractor tables ------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            revenue_million INTEGER,
            operating_income_million INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            currency TEXT PRIMARY KEY,
            rate_to_usd REAL,
            year INTEGER
        );
        """
    )


def populate_entities(cur: sqlite3.Cursor):
    entities = [
        (1, "AES Consolidated", 1),  # the one we need
        (2, "Eletropaulo", 0),
        (3, "Sul", 0),
        (4, "Other", 0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO entities (entity_id, name, is_consolidated) VALUES (?,?,?);",
        entities,
    )


def populate_unrecognized_tax_detail(cur: sqlite3.Cursor):
    # Data for AES Consolidated – *the truth we need*
    consolidated_rows = [
        (2015, 1, 364),
        (2016, 1, 352),
        (2017, 1, 348),
    ]

    # Synthetic, irrelevant data for other entities to confuse things
    random.seed(42)
    other_rows = []
    for year in (2014, 2015, 2016, 2017):
        # Eletropaulo (id=2)
        other_rows.append((year, 2, random.randint(50, 80)))
        # Sul (id=3)
        other_rows.append((year, 3, random.randint(30, 60)))
        # Other (id=4)
        other_rows.append((year, 4, random.randint(10, 40)))

    cur.executemany(
        "INSERT OR REPLACE INTO unrecognized_tax_detail (year, entity_id, balance_dec_31_million) VALUES (?,?,?);",
        consolidated_rows + other_rows,
    )


def populate_distractors(cur: sqlite3.Cursor):
    # segments table – irrelevant financials
    segments = [
        (1, "Renewables", 1500, 300),
        (2, "Utilities", 2000, 250),
        (3, "Infrastructure", 500, 50),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO segments (segment_id, name, revenue_million, operating_income_million) VALUES (?,?,?,?);",
        segments,
    )

    # fx rates – totally unrelated
    fx = [
        ("BRL", 0.31, 2016),
        ("EUR", 1.11, 2016),
        ("CLP", 0.0015, 2016),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO fx_rates (currency, rate_to_usd, year) VALUES (?,?,?);",
        fx,
    )


def create_database(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_entities(cur)
    populate_unrecognized_tax_detail(cur)
    populate_distractors(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)

    print(f"Augmented synthetic finance DB created at {args.output}")


if __name__ == "__main__":
    main()