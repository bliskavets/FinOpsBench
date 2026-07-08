import argparse
import sqlite3
from typing import Dict, List

"""
This augmented database generator makes the schema noticeably more complex
than the initial single-table version.  
Information about minimum payments is now spread across three tables:

1. periods              – one row per reporting period (e.g. "2010")
2. payment_components    – one row per kind of commitment (e.g. "operating_leases")
3. period_component_amt – bridge table holding the actual amount

Several additional – but ultimately irrelevant – periods and components are
inserted to increase the chance an agent chooses a wrong path.  
All amounts are stored in whole US-dollar units (no scaling).
"""

# ---------------------------------------------------------------------------
# Core data that IS relevant to the question we ultimately want to answer
# ---------------------------------------------------------------------------
BASE_DATA: Dict[str, Dict[str, int]] = {
    "2010": {
        "total": 283_987,
        "capital_leases": 7_260,
        "operating_leases": 25_978,
        "sponsorship_lic_other": 250_749,
    },
    "2011": {
        "total": 146_147,
        "capital_leases": 4_455,
        "operating_leases": 17_710,
        "sponsorship_lic_other": 123_982,
    },
    "2012": {
        "total": 108_377,
        "capital_leases": 3_221,
        "operating_leases": 15_358,
        "sponsorship_lic_other": 89_798,
    },
    "2013": {
        "total": 59_947,
        "capital_leases": 36_838,
        "operating_leases": 10_281,
        "sponsorship_lic_other": 12_828,
    },
    "2014": {
        "total": 13_998,
        "capital_leases": 2_014,
        "operating_leases": 8_371,
        "sponsorship_lic_other": 5_627,
    },
    "thereafter": {
        "total": 25_579,
        "capital_leases": 2_014,
        "operating_leases": 22_859,
        "sponsorship_lic_other": 2_720,
    },
    "total": {
        "total": 638_035,
        "capital_leases": 51_774,
        "operating_leases": 100_557,
        "sponsorship_lic_other": 485_704,
    },
}

# ---------------------------------------------------------------------------
# Extra noisy data to make the DB larger / more distracting.  These rows do
# NOT influence the correct answer but look plausible in the same schema.
# ---------------------------------------------------------------------------
DISTRACTOR_PERIODS: Dict[str, Dict[str, int]] = {
    "2008": {
        "total": 310_000,
        "capital_leases": 5_100,
        "operating_leases": 30_000,
        "sponsorship_lic_other": 274_900,
        "maintenance_contracts": 12_500,
    },
    "2009": {
        "total": 295_500,
        "capital_leases": 4_800,
        "operating_leases": 27_600,
        "sponsorship_lic_other": 263_100,
        "maintenance_contracts": 10_000,
    },
    "2015": {
        "total": 12_345,
        "capital_leases": 1_111,
        "operating_leases": 3_333,
        "sponsorship_lic_other": 7_901,
        "maintenance_contracts": 0,
    },
}

# Extra components entirely irrelevant to the task
EXTRA_COMPONENTS: List[str] = [
    "maintenance_contracts",          # random other commitment type
    "interest_expense",              # for capital leases disclosure
]


# ---------------------------------------------------------------------------
# Database creation helpers
# ---------------------------------------------------------------------------

CREATE_STATEMENTS = [
    """CREATE TABLE IF NOT EXISTS periods (
            period_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT UNIQUE
        )""",
    """CREATE TABLE IF NOT EXISTS payment_components (
            component_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE
        )""",
    """CREATE TABLE IF NOT EXISTS period_component_amt (
            period_id     INTEGER,
            component_id  INTEGER,
            amount        INTEGER,
            PRIMARY KEY (period_id, component_id),
            FOREIGN KEY (period_id)    REFERENCES periods(period_id),
            FOREIGN KEY (component_id) REFERENCES payment_components(component_id)
        )""",
]


def build_augmented_db(path: str = "synthetic_finance.db") -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    for stmt in CREATE_STATEMENTS:
        cur.execute(stmt)

    # ------------------------------------------------------------------
    # Insert components first so we can look up their IDs quickly
    # ------------------------------------------------------------------
    all_components = set()
    for comp_dict in [BASE_DATA, DISTRACTOR_PERIODS]:
        for data in comp_dict.values():
            all_components.update(data.keys())
    all_components.update(EXTRA_COMPONENTS)

    component_id_map: Dict[str, int] = {}
    for name in sorted(all_components):
        cur.execute("INSERT OR IGNORE INTO payment_components(name) VALUES (?)", (name,))
    conn.commit()
    # Reload with ids
    cur.execute("SELECT component_id, name FROM payment_components")
    component_id_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Helper to insert period labels and get ID back
    # ------------------------------------------------------------------
    def ensure_period(label: str) -> int:
        cur.execute("INSERT OR IGNORE INTO periods(label) VALUES (?)", (label,))
        conn.commit()
        cur.execute("SELECT period_id FROM periods WHERE label = ?", (label,))
        return cur.fetchone()[0]

    # Insert base and distractor data
    def insert_dataset(dataset: Dict[str, Dict[str, int]]):
        for period_label, comp_dict in dataset.items():
            p_id = ensure_period(period_label)
            for comp_name, amount in comp_dict.items():
                c_id = component_id_map[comp_name]
                cur.execute(
                    "INSERT OR REPLACE INTO period_component_amt(period_id, component_id, amount) VALUES (?,?,?)",
                    (p_id, c_id, amount),
                )
        conn.commit()

    insert_dataset(BASE_DATA)
    insert_dataset(DISTRACTOR_PERIODS)

    # Also add explicit zero rows for irrelevant combinations to increase row count
    for period_label in ["2006", "2007", "archived_total"]:
        p_id = ensure_period(period_label)
        for comp_name in all_components:
            c_id = component_id_map[comp_name]
            # only insert if not already existing
            cur.execute(
                "INSERT OR IGNORE INTO period_component_amt(period_id, component_id, amount) VALUES (?,?,?)",
                (p_id, c_id, 0),
            )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point so the grader can run `python synthetic_db_generator_augmented.py`
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB path to create")
    args = parser.parse_args()

    build_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")