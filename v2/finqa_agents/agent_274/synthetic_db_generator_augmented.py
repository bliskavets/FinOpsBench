import argparse
import sqlite3
from pathlib import Path


###############################################################################
#  Synthetic DB (augmented version)
#  --------------------------------
#  We dramatically complicate the original single‐table layout by modelling
#  multiple contracts, multiple cost components per (contract, period) pair and
#  normalising everything into three tables.
#
#    contracts(id, name)
#    periods(id, label, start_year)
#    cost_components(id, contract_id, period_id, component_type, amount_thousands)
#
#  Only one specific contract – “Long-Term Transportation Agreement” – contains
#  the data that is relevant for answering the task.  Two additional contracts
#  are inserted purely to distract the agent.
###############################################################################

PRIMARY_CONTRACT_NAME = "Long-Term Transportation Agreement"
DISTRACTOR_CONTRACTS = [
    "Unrelated Pipeline Lease",
    "Canadian Refinery Turnaround Reserve",
]

# Original cost schedule (amounts *in thousands*) for the primary contract
_PRIMARY_SCHEDULE = {
    "2018": 148_716,
    "2019": 132_547,
    "2020": 119_639,
    "2021": 107_400,
    "2022": 102_884,
    "thereafter": 857_454,
}


###############################################################################
#                               Helper routines
###############################################################################

def _split_into_components(total: int) -> list[tuple[str, int]]:
    """Split *total* into two components (principal & interest).

    We use an 80 / 20 split whilst ensuring everything stays integral.
    """
    principal = int(round(total * 0.80))
    interest = total - principal  # exact remainder so the sum is preserved
    return [
        ("principal", principal),
        ("interest", interest),
    ]


def _insert_contract(conn: sqlite3.Connection, contract_name: str) -> int:
    cur = conn.execute(
        "INSERT INTO contracts (name) VALUES (?);",
        (contract_name,),
    )
    return cur.lastrowid


def _insert_period_if_needed(conn: sqlite3.Connection, label: str) -> int:
    cur = conn.execute("SELECT id FROM periods WHERE label = ?;", (label,))
    row = cur.fetchone()
    if row is not None:
        return row[0]

    # For simplicity we derive start_year from the label when possible; for
    # 'thereafter' we store NULL.
    try:
        start_year = int(label)
    except ValueError:
        start_year = None

    cur = conn.execute(
        "INSERT INTO periods (label, start_year) VALUES (?, ?);",
        (label, start_year),
    )
    return cur.lastrowid


def _populate_primary_contract(conn: sqlite3.Connection, contract_id: int):
    for label, total in _PRIMARY_SCHEDULE.items():
        period_id = _insert_period_if_needed(conn, label)
        for comp_type, amount in _split_into_components(total):
            conn.execute(
                """
                INSERT INTO cost_components (contract_id, period_id, component_type, amount_thousands)
                VALUES (?, ?, ?, ?);
                """,
                (contract_id, period_id, comp_type, amount),
            )


def _populate_distractor_contract(conn: sqlite3.Connection, contract_id: int):
    import random

    # Create some completely different numbers and also some overlapping period
    # labels to increase ambiguity.
    random.seed(contract_id)
    for label in ["2018", "2019", "2020", "thereafter", "2030+"]:
        period_id = _insert_period_if_needed(conn, label)
        total = random.randint(10_000, 90_000)
        # Only a single component called "lump_sum" – yet another source of noise
        conn.execute(
            """
            INSERT INTO cost_components (contract_id, period_id, component_type, amount_thousands)
            VALUES (?, ?, ?, ?);
            """,
            (contract_id, period_id, "lump_sum", total),
        )


###############################################################################
#                                Main entry-point
###############################################################################

def create_schema(conn: sqlite3.Connection):
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS contracts (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT UNIQUE NOT NULL,
            start_year  INTEGER
        );

        CREATE TABLE IF NOT EXISTS cost_components (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            contract_id      INTEGER NOT NULL REFERENCES contracts(id),
            period_id        INTEGER NOT NULL REFERENCES periods(id),
            component_type   TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        );
        """
    )


def populate_database(conn: sqlite3.Connection):
    # Primary contract
    primary_id = _insert_contract(conn, PRIMARY_CONTRACT_NAME)
    _populate_primary_contract(conn, primary_id)

    # Distractors
    for name in DISTRACTOR_CONTRACTS:
        distractor_id = _insert_contract(conn, name)
        _populate_distractor_contract(conn, distractor_id)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (SQLite)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()