import os
import sqlite3
from typing import List, Optional, Any

# When the evaluation framework runs, it will set the path to the DB via this env variable.
DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the augmented synthetic DB."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# Helper / primitive tools (fine-grained on purpose)
# -----------------------------------------------------------------------------

def get_airline_id(airline_name: str) -> Optional[int]:
    """Return the internal database id for the given airline name (case-insensitive).

    If the airline does not exist, ``None`` is returned.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT id FROM airlines WHERE lower(name) = ?
            """,
            (airline_name.lower().strip(),),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])


def list_models_in_airline(airline_name: str) -> List[str]:
    """Return a list of aircraft model names that are present in the fleet of the
    specified airline.  Each model will appear **once**, even if multiple copies
    exist in the fleet.
    """
    airline_id = get_airline_id(airline_name)
    if airline_id is None:
        return []

    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT am.name
            FROM fleets f
            JOIN aircraft_models am ON f.model_id = am.id
            WHERE f.airline_id = ?
            ORDER BY am.name
            """,
            (airline_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_manufacturer_for_model(model_name: str) -> Optional[str]:
    """Return the manufacturer name for the supplied aircraft *model_name*.

    Example::
        get_manufacturer_for_model("Airbus A321") -> "Airbus"
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT mfr.name
            FROM aircraft_models am
            JOIN manufacturers mfr ON am.manufacturer_id = mfr.id
            WHERE lower(am.name) = ?
            """,
            (model_name.lower().strip(),),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def get_spec_for_model(model_name: str, spec_key: str) -> Optional[Any]:
    """Retrieve a specific technical spec (``spec_key``) for a given aircraft model.

    For this scenario the relevant spec_key is ``"avg_seating_capacity"``.
    The value is returned as a *string* mirroring its storage in the DB; callers
    can cast as needed.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT spec_val
            FROM aircraft_specs s
            JOIN aircraft_models am ON s.model_id = am.id
            WHERE lower(am.name) = ? AND s.spec_key = ?
            """,
            (model_name.lower().strip(), spec_key),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


# -----------------------------------------------------------------------------
# Higher-level convenience composite tools
# -----------------------------------------------------------------------------

def compute_average_capacity_for_models(model_names: List[str]) -> Optional[int]:
    """Given a list of *model_names*, compute the arithmetic mean of their
    ``avg_seating_capacity`` (rounded to the nearest integer). If none of the
    supplied models have that spec available, ``None`` is returned.
    """
    capacities: List[int] = []
    for name in model_names:
        val = get_spec_for_model(name, "avg_seating_capacity")
        if val is None:
            continue
        try:
            capacities.append(int(float(val)))
        except ValueError:
            # Skip specs that cannot be parsed into a number (should not happen here)
            continue

    if not capacities:
        return None
    return int(round(sum(capacities) / len(capacities)))


def list_models_by_manufacturer(manufacturer_name: str) -> List[str]:
    """Return all model names produced by a given *manufacturer_name* (case-insensitive).
    Decoy helper that might return models across *all* airlines.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT am.name
            FROM aircraft_models am
            JOIN manufacturers mfr ON am.manufacturer_id = mfr.id
            WHERE lower(mfr.name) = ?
            ORDER BY am.name
            """,
            (manufacturer_name.lower().strip(),),
        )
        return [row[0] for row in cur.fetchall()]
