import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper utilities -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _ensure_parent_exists(path: Path) -> None:
    """Create parent directories for *path* if they do not yet exist."""
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)


def _connect(db_path: str) -> sqlite3.Connection:
    """Return a connection to the SQLite database located at *db_path*."""
    p = Path(db_path)
    _ensure_parent_exists(p)
    # `detect_types` ensures that any date / datetime columns we may add later
    # are handled properly (forward-compatibility for further augmentation).
    return sqlite3.connect(p)

# ---------------------------------------------------------------------------
# Schema creation ------------------------------------------------------------
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1. Master table of share types ----------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS share_types (
            id              INTEGER PRIMARY KEY,
            name            TEXT UNIQUE NOT NULL
        );
        """
    )

    # 2. Year-end balances ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nonvested_shares_balance (
            share_type_id       INTEGER NOT NULL,
            fiscal_year         INTEGER NOT NULL,
            shares_thousands    INTEGER NOT NULL,
            PRIMARY KEY (share_type_id, fiscal_year),
            FOREIGN KEY (share_type_id) REFERENCES share_types(id)
        );
        """
    )

    # 3. In-year movements for each share type ------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS nonvested_share_movements (
            share_type_id       INTEGER NOT NULL,
            fiscal_year         INTEGER NOT NULL,
            movement_type       TEXT NOT NULL,   -- e.g. granted / forfeited / vested
            amount_thousands    INTEGER NOT NULL,
            FOREIGN KEY (share_type_id) REFERENCES share_types(id)
        );
        """
    )

    # 4. Option intrinsic values – *noise* table ----------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS option_intrinsic_values (
            fiscal_year INTEGER PRIMARY KEY,
            intrinsic_value_mil INTEGER NOT NULL
        );
        """
    )

    # 5. Cash received from option exercises – more *noise* ------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS option_exercise_cash (
            fiscal_year INTEGER PRIMARY KEY,
            cash_mil    INTEGER NOT NULL
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data population ------------------------------------------------------------
# ---------------------------------------------------------------------------

def _populate_share_types(cur: sqlite3.Cursor) -> None:
    names = [
        "incentive_performance_unit",  # id 1  – relevant to the question
        "restricted_stock_unit",       # id 2  – distractor
        "stock_option",                # id 3  – distractor
    ]
    cur.executemany("INSERT OR IGNORE INTO share_types (name) VALUES (?);", [(n,) for n in names])


def _fetch_share_type_ids(cur: sqlite3.Cursor) -> dict:
    cur.execute("SELECT id, name FROM share_types;")
    return {name: id_ for id_, name in cur.fetchall()}


def _populate_balances_and_movements(cur: sqlite3.Cursor, ids: dict) -> None:
    # Year-end balances (in thousands)
    balances: List[Tuple[int, int, int]] = [
        # Relevant share type ------------------------------------------------
        (ids["incentive_performance_unit"], 2012, 1119),
        (ids["incentive_performance_unit"], 2013, 1647),
        # Distractor share type ---------------------------------------------
        (ids["restricted_stock_unit"], 2012, 3061),
        (ids["restricted_stock_unit"], 2013, 3483),
        # Another distractor --------------------------------------------------
        (ids["stock_option"], 2013, 0),  # options are not *non-vested* but kept for noise
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO nonvested_shares_balance
            (share_type_id, fiscal_year, shares_thousands)
        VALUES (?, ?, ?);
        """,
        balances,
    )

    # In-year movements (subset shown — enough to reconstruct balances)
    movements: List[Tuple[int, int, str, int]] = [
        # Incentive/performance units (relevant)
        (ids["incentive_performance_unit"], 2013, "granted", 926),
        (ids["incentive_performance_unit"], 2013, "vested_released", -326),
        (ids["incentive_performance_unit"], 2013, "forfeited", -72),
        # Provide some 2012 movements as well (noise)
        (ids["incentive_performance_unit"], 2012, "granted", 750),
        (ids["incentive_performance_unit"], 2012, "vested_released", -400),
        # Restricted stock units (distractor movements)
        (ids["restricted_stock_unit"], 2013, "granted", 1288),
        (ids["restricted_stock_unit"], 2013, "vested_released", -674),
        (ids["restricted_stock_unit"], 2013, "forfeited", -192),
    ]
    cur.executemany(
        """
        INSERT INTO nonvested_share_movements
            (share_type_id, fiscal_year, movement_type, amount_thousands)
        VALUES (?, ?, ?, ?);
        """,
        movements,
    )


def _populate_noise_tables(cur: sqlite3.Cursor) -> None:
    # Option intrinsic values ------------------------------------------------
    intrinsic_vals = [
        (2011, 4),
        (2012, 37),
        (2013, 86),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO option_intrinsic_values (fiscal_year, intrinsic_value_mil) VALUES (?, ?);",
        intrinsic_vals,
    )

    # Cash received from option exercises -----------------------------------
    cash_vals = [
        (2011, 41),
        (2012, 118),
        (2013, 208),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO option_exercise_cash (fiscal_year, cash_mil) VALUES (?, ?);",
        cash_vals,
    )

# ---------------------------------------------------------------------------
# Main entry point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance database containing additional tables and noise data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the generated SQLite database.",
    )
    args = parser.parse_args()

    conn = _connect(args.output)
    try:
        _create_schema(conn)
        cur = conn.cursor()
        _populate_share_types(cur)
        ids = _fetch_share_type_ids(cur)
        _populate_balances_and_movements(cur, ids)
        _populate_noise_tables(cur)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
