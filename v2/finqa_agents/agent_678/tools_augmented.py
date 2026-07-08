import sqlite3
from functools import lru_cache
from typing import List, Tuple, Union

"""
###########################################################################
 tools_augmented.py
###########################################################################
A richer collection of tools that interact with the *augmented* synthetic
financial database produced by `synthetic_db_generator_augmented.py`.

The tables that matter are:
    entities(id, name, entity_type)
    debt_instruments(id, entity_id, instrument_name, instrument_type, currency)
    instrument_maturities(id, instrument_id, year, amount_millions)

The design goal is to force an agent to chain together several calls in
order to compute an entity-level maturity amount for a given year and then a
percentage change across years.

Several convenience / distraction tools are included; only a subset is
required to obtain the correct answer.  No tool gives the final answer in a
single call.
"""

# -----------------------------------------------------------------------
#                          Low-level DB access                           
# -----------------------------------------------------------------------

DATABASE_PATH = "synthetic_finance.db"


@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached connection to the synthetic finance SQLite DB."""
    return sqlite3.connect(DATABASE_PATH)

# -----------------------------------------------------------------------
#                                TOOLS                                   
# -----------------------------------------------------------------------

def get_entity_id(entity_name: str) -> int:
    """Return the numeric *id* of the entity whose *name* matches exactly.

    Example:
        >>> get_entity_id("Citigroup Parent Company")
        1  # (numeric id, value depends on data generator)
    """
    cur = _get_connection().cursor()
    cur.execute("SELECT id FROM entities WHERE name = ?;", (entity_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown entity name '{entity_name}'.")
    return int(row[0])


def list_debt_instruments(entity_id: int, instrument_type: str = None) -> List[Tuple[int, str]]:
    """Return a list of (instrument_id, instrument_name) for the *entity_id*.

    Optional argument *instrument_type* can be provided to filter rows
    (e.g., "Fixed", "Floating").  When omitted, all instruments are returned.
    """
    cur = _get_connection().cursor()
    if instrument_type is None:
        cur.execute(
            "SELECT id, instrument_name FROM debt_instruments WHERE entity_id = ?;",
            (entity_id,),
        )
    else:
        cur.execute(
            """
            SELECT id, instrument_name
              FROM debt_instruments
             WHERE entity_id = ? AND instrument_type = ?;
            """,
            (entity_id, instrument_type),
        )
    rows = cur.fetchall()
    # Convert to ints for consistency (sqlite returns ints already but be explicit)
    return [(int(r[0]), str(r[1])) for r in rows]


def get_instrument_maturity(instrument_id: int, year: int) -> int:
    """Return the maturity amount (in millions USD) for *instrument_id* in *year*.
    Raises ValueError if no record exists.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT amount_millions
          FROM instrument_maturities
         WHERE instrument_id = ? AND year = ?;
        """,
        (instrument_id, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No maturity information for instrument_id {instrument_id} in year {year}."
        )
    return int(row[0])


# -----------------------------------------------------------------------
#                        Generic math helper tools                       
# -----------------------------------------------------------------------

def calculate_percent_change(old_value: Union[int, float], new_value: Union[int, float], decimals: int = 1) -> float:
    """Compute and round the percent change from *old_value* to *new_value*.

    Formula: ((new − old) / old) × 100.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change from a base of 0.")
    change = (new_value - old_value) / old_value * 100.0
    return round(change, decimals)


def format_percentage(value: Union[int, float]) -> str:
    """Return a string with *value* formatted as a percentage with 1 decimal."""
    return f"{value:.1f}%"

# -----------------------------------------------------------------------
#                           Distraction tools                            
# -----------------------------------------------------------------------

def get_average_interest_rate(entity_name: str) -> float:
    """Return a mocked-up average interest rate for *entity_name*.

    This information is *not* required to answer the current question but is
    included to increase the branching factor of possible strategies.
    """
    # Deterministic hash-based pseudo value so tests are repeatable
    pseudo_rate = (abs(hash(entity_name)) % 300) / 10 + 1.0  # yields 1.0–31.9
    return round(pseudo_rate, 2)


# Explicit export list for smol-agents discovery
__all__ = [
    "get_entity_id",
    "list_debt_instruments",
    "get_instrument_maturity",
    "calculate_percent_change",
    "format_percentage",
    "get_average_interest_rate",  # distraction
]
