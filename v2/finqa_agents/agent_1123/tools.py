import sqlite3
from pathlib import Path
from typing import List, Dict, Union

# ---------------------------------------------------------------------------
# Tooling layer for the refinery-capacity synthetic environment.
# ---------------------------------------------------------------------------
# Each function below is an *actionable tool* that an agent can call.
# Internally each tool opens a read-only connection to the sqlite database
# generated in the previous step (synthetic_finance.db by default) and
# returns information in standard Python data types (int / float / list / dict).
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")

###########################################################
# Helper – internal only, *not* part of the public toolkit
###########################################################

def _query_db(query: str, params: Union[tuple, list] = ()):  # noqa: D401 – internal helper
    """Execute a read-only query and return all fetched rows."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found. Make sure the "
            "synthetic_db_generator.py script has been run first."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

######################
# Public agent tools #
######################

def fetch_refinery_capacity(location_keyword: str, year: int = 2008) -> int:
    """Return the crude-oil refining capacity (in thousands of barrels per day) for the refinery whose location contains the given keyword for the specified year.

    The *location_keyword* match is case-insensitive and can be a fragment such as "Robinson" or "Robinson, Illinois".
    """
    # Currently only 2008 data exist, but keep *year* arg for forward compatibility.
    if year != 2008:
        raise ValueError("Only year 2008 is available in this synthetic DB.")

    rows = _query_db(
        "SELECT capacity_2008 AS capacity, location FROM refinery_capacity WHERE LOWER(location) LIKE '%' || LOWER(?) || '%'",
        (location_keyword,),
    )
    if not rows:
        raise ValueError(f"No refinery found whose location contains '{location_keyword}'.")
    # If multiple rows match we pick the first; agent can disambiguate by refining keyword.
    return rows[0]["capacity"]

def fetch_all_refinery_capacities(year: int = 2008) -> List[Dict[str, Union[str, int]]]:
    """Return a list with the capacity (in thousands of barrels per day) of every refinery for the specified year.

    Each list element is a dict: {"location": <str>, "capacity": <int>}
    """
    if year != 2008:
        raise ValueError("Only year 2008 is available in this synthetic DB.")

    rows = _query_db("SELECT location, capacity_2008 AS capacity FROM refinery_capacity")
    return [{"location": r["location"], "capacity": r["capacity"]} for r in rows]

def sum_capacities(capacity_entries: List[Dict[str, Union[str, int]]]) -> int:
    """Return the sum of the *capacity* values across the provided list of entries.

    This is a small utility to encourage a multi-hop reasoning chain: first fetch
    the list via *fetch_all_refinery_capacities* and then call *sum_capacities*
    instead of obtaining the total directly from the database.
    """
    return sum(entry["capacity"] for entry in capacity_entries)

def compute_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Return the percentage `part / whole * 100` formatted with the requested number of decimal places.

    Useful for turning numeric quantities obtained from other tools into the
    exact answer format expected by the evaluator (e.g. "20.1%" instead of 20.089…).
    """
    if whole == 0:
        raise ValueError("Argument 'whole' cannot be zero for percentage calculation.")
    pct = (part / whole) * 100
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)

############################################################
# "Distractor" tool – not actually needed but looks useful
############################################################

def list_all_refinery_locations() -> List[str]:
    """Return a plain list of every refinery location contained in the database.

    This tool is **not** required to solve the current question but is exposed
    to make the search space a bit larger for the agent.
    """
    rows = _query_db("SELECT location FROM refinery_capacity")
    return [row["location"] for row in rows]
