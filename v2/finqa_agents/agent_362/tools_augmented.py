import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
Augmented toolset for the Fleet-CNG synthetic environment.
Tools are thin wrappers around the augmented SQLite database created by
`synthetic_db_generator_augmented.py`.

The DB file is expected to live in the same folder as this file with the name
`synthetic_finance.db`.
"""

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _connect() -> sqlite3.Connection:
    """Internal helper ― returns a *read-only* connection to the DB."""
    return sqlite3.connect(str(DB_PATH))


# ---------------------------------------------------------------------------
#   Core, task-critical tools
# ---------------------------------------------------------------------------

def get_vehicle_count_by_business_line(line_name: str) -> int:
    """Return the vehicle_count metric value for the requested business line.

    Parameters
    ----------
    line_name : str
        Case-insensitive name of the business line (e.g. "residential").
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT vim.metric_value
            FROM business_line bl
            JOIN vehicle_inventory_metrics vim
                  ON bl.id = vim.business_line_id
            WHERE lower(bl.name) = lower(?)
              AND vim.metric_key = 'vehicle_count'
            """,
            (line_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Vehicle count metric for business line '{line_name}' not found.")
        return int(row[0])


def get_fuel_mix_percentage(fuel_name: str) -> float:
    """Return the fleet-wide mix percentage for a given fuel type (e.g. "cng")."""
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT ffm.mix_percentage
            FROM fuel_type ft
            JOIN fleet_fuel_mix ffm ON ft.id = ffm.fuel_type_id
            WHERE lower(ft.name) = lower(?)
            """,
            (fuel_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Fuel mix percentage for '{fuel_name}' not found.")
        return float(row[0])


# ---------------------------------------------------------------------------
#   Supplementary / convenience tools (may or may not help solving the task)
# ---------------------------------------------------------------------------

def list_all_business_lines() -> List[str]:
    """Return a list of all business line names present in the DB."""
    with _connect() as conn:
        cur = conn.execute("SELECT name FROM business_line ORDER BY name")
        return [r[0] for r in cur.fetchall()]


def get_average_vehicle_age(line_name: str) -> float:
    """Return the average_age metric for the specified business line."""
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT vim.metric_value
            FROM business_line bl
            JOIN vehicle_inventory_metrics vim
                  ON bl.id = vim.business_line_id
            WHERE lower(bl.name) = lower(?)
              AND vim.metric_key = 'average_age'
            """,
            (line_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Average age metric for business line '{line_name}' not found.")
        return float(row[0])


def get_corporate_kpi(kpi_name: str) -> float:
    """Return the value of a fleet-level KPI stored in the corporate_fleet_kpis table."""
    with _connect() as conn:
        cur = conn.execute(
            "SELECT kpi_value FROM corporate_fleet_kpis WHERE kpi_name = ?", (kpi_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"KPI '{kpi_name}' not found in database.")
        return float(row[0])


def list_all_kpis() -> List[Tuple[str, float]]:
    """Return all KPIs and their values (useful but potentially distracting)."""
    with _connect() as conn:
        cur = conn.execute("SELECT kpi_name, kpi_value FROM corporate_fleet_kpis ORDER BY kpi_name")
        return cur.fetchall()


# ---------------------------------------------------------------------------
#   Absolutely unrelated – red-herring tools
# ---------------------------------------------------------------------------

def get_facility_next_audit_date(facility_id: int) -> str:
    """Return the next audit date for the given facility – **not useful** for the main task."""
    with _connect() as conn:
        cur = conn.execute(
            "SELECT next_audit_date FROM facility_maintenance_schedule WHERE facility_id = ?",
            (facility_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Facility ID not found in schedule table")
        return str(row[0])


__all__ = [
    # core tools
    "get_vehicle_count_by_business_line",
    "get_fuel_mix_percentage",
    # supplementary
    "list_all_business_lines",
    "get_average_vehicle_age",
    "get_corporate_kpi",
    "list_all_kpis",
    # red-herring
    "get_facility_next_audit_date",
]
