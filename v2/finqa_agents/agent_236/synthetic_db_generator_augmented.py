import argparse
import os
import random
import sqlite3
from typing import Dict, List, Tuple


# ----------------------------- Helpers ------------------------------------

def _safe_remove(path: str):
    """Remove an existing file if it exists (handy for repeatable CI runs)."""
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def _create_schema(cur: sqlite3.Cursor):
    """Create a richer schema that splits the simple roll-forward table into
    multiple related tables plus several seemingly relevant but ultimately
    unnecessary tables.  This increases reasoning depth for an agent.
    """

    # Core tables needed for the answer
    cur.execute(
        """
        CREATE TABLE fiscal_year (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE valuation_metric (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE valuation_value (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL,
            metric_id       INTEGER NOT NULL,
            amount          INTEGER NOT NULL,              -- stored in thousands
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_year(id),
            FOREIGN KEY(metric_id)      REFERENCES valuation_metric(id)
        );
        """
    )

    # Distraction tables not required for the answer (agents may stumble here)
    cur.execute(
        """
        CREATE TABLE nol_balances (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL,
            jurisdiction    TEXT,
            amount          INTEGER,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_year(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_comp_expense (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL,
            plan_name       TEXT,
            expense_amount  INTEGER,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_year(id)
        );
        """
    )


def _populate_core_data(cur: sqlite3.Cursor):
    """Insert the valuation allowance roll-forward data for 2014-2018.

    Numbers for 2015-2017 come directly from the disclosure.  Additional years
    (2014 & 2018) are synthetic noise intended to mislead weak agents.
    """

    # ------------- 1.  Fiscal years ----------------
    fiscal_years: List[Tuple[int, str]] = [
        (2014, "EOG Resources – fiscal year 2014"),
        (2015, "EOG Resources – fiscal year 2015"),
        (2016, "EOG Resources – fiscal year 2016"),
        (2017, "EOG Resources – fiscal year 2017"),
        (2018, "EOG Resources – fiscal year 2018"),
    ]
    cur.executemany("INSERT INTO fiscal_year(year, description) VALUES (?, ?);", fiscal_years)

    # Map year to generated id for FK usage
    cur.execute("SELECT id, year FROM fiscal_year;")
    fy_map: Dict[int, int] = {year: fid for fid, year in cur.fetchall()}

    # ------------- 2.  Valuation metrics ------------
    metrics: List[Tuple[str, str]] = [
        ("beginning balance", "Balance of valuation allowance at start of fiscal year (in thousands)."),
        ("increase", "Increase attributed to generation of tax NOLs and other deferred tax assets."),
        ("decrease", "Decrease associated with adjustments to certain deferred tax assets."),
        ("other adjustments", "Other adjustments including FX and statutory rate changes."),
        ("ending balance", "Balance of valuation allowance at end of fiscal year (in thousands)."),
    ]
    cur.executemany("INSERT INTO valuation_metric(name, description) VALUES (?, ?);", metrics)

    cur.execute("SELECT id, name FROM valuation_metric;")
    metric_map: Dict[str, int] = {name: mid for mid, name in cur.fetchall()}

    # ------------- 3.  Core numeric data ------------
    # Real disclosure numbers for 2015-2017 (in thousands)
    disclosure: Dict[int, Dict[str, int]] = {
        2015: {
            "beginning balance": 463_018,
            "increase": 146_602,
            "decrease": 4_315,
            "other adjustments": -99_178,
            "ending balance": 506_127,
        },
        2016: {
            "beginning balance": 506_127,
            "increase": 37_221,
            "decrease": 12_667,
            "other adjustments": -147_460,
            "ending balance": 383_221,
        },
        2017: {
            "beginning balance": 383_221,
            "increase": 67_333,
            "decrease": 13_687,
            "other adjustments": 29_554,
            "ending balance": 466_421,
        },
    }

    # Synthetic noise data for 2014 & 2018 (plausible but irrelevant)
    random.seed(42)
    for yr in (2014, 2018):
        base = random.randint(350_000, 470_000)
        disclosure[yr] = {
            "beginning balance": base,
            "increase": random.randint(20_000, 80_000),
            "decrease": random.randint(5_000, 20_000),
            "other adjustments": random.randint(-150_000, 50_000),
            "ending balance": base + random.randint(-50_000, 50_000),
        }

    # Insert into DB
    valuation_rows: List[Tuple[int, int, int]] = []
    for yr, metrics_dict in disclosure.items():
        fy_id = fy_map[yr]
        for metric_name, value in metrics_dict.items():
            metric_id = metric_map[metric_name]
            valuation_rows.append((fy_id, metric_id, value))

    cur.executemany(
        """
        INSERT INTO valuation_value(fiscal_year_id, metric_id, amount)
        VALUES (?,?,?);
        """,
        valuation_rows,
    )

    # ------------- 4.  Populate distraction tables -- purely random --------
    # NOL balances – completely irrelevant to the target answer
    nol_rows: List[Tuple[int, str, int]] = []
    jurisdictions = ["US", "Canada", "UK", "Trinidad", "China"]
    for yr in fy_map.keys():
        for jur in jurisdictions:
            nol_rows.append((fy_map[yr], jur, random.randint(10_000, 1_000_000)))
    cur.executemany(
        "INSERT INTO nol_balances(fiscal_year_id, jurisdiction, amount) VALUES (?,?,?);",
        nol_rows,
    )

    # Stock-based compensation expense – more noise
    stock_rows: List[Tuple[int, str, int]] = []
    plans = ["ESPP", "RSU", "SAR", "Options"]
    for yr in fy_map.keys():
        for plan in plans:
            stock_rows.append((fy_map[yr], plan, random.randint(1_000, 50_000)))
    cur.executemany(
        "INSERT INTO stock_comp_expense(fiscal_year_id, plan_name, expense_amount) VALUES (?,?,?);",
        stock_rows,
    )


# ----------------------------- Entry-point ---------------------------------

def create_augmented_db(db_path: str = "synthetic_finance.db"):
    """Public API used by the grading harness to (re)generate the DB."""

    _safe_remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_core_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build an augmented synthetic finance DB with extra complexity.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where the SQLite DB should be saved")
    args = parser.parse_args()

    create_augmented_db(args.output)
