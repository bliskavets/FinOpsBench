import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

#############################
# Internal helper utilities #
#############################

def _query_single_value(sql: str, params: tuple = ()) -> float:
    """Execute a SQL query expected to return a single numeric value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for supplied parameters")
        return float(row[0])


def _query_single_id(sql: str, params: tuple = ()) -> int:
    """Execute a SQL query expected to return a single integer id."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Identifier not found for supplied parameters")
        return int(row[0])

######################
# Public Tooling API #
######################

def list_fiscal_years(start_year: int, end_year: int) -> List[int]:
    """
    Return an inclusive list of fiscal year labels between start_year and end_year (ascending).

    Example
    -------
    >>> list_fiscal_years(2017, 2019)
    [2017, 2018, 2019]
    """
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")
    return list(range(start_year, end_year + 1))


def get_position_type_id(position_type_name: str) -> int:
    """
    Retrieve the internal identifier associated with a given position type.

    Example position type names include:
      - 'net_loss_reclassified'
      - 'net_gain_mark_to_market'
      - 'grain_inventory_mtm'
    """
    sql = "SELECT id FROM position_type WHERE name = ?"
    return _query_single_id(sql, (position_type_name,))


def get_classification_stage_id(stage_name: str) -> int:
    """
    Retrieve the internal identifier associated with a given classification stage.

    Typical stage names:
      - 'segment_operating_profit'
      - 'unallocated_corporate_items'
      - 'other_internal_category'
    """
    sql = "SELECT id FROM classification_stage WHERE name = ?"
    return _query_single_id(sql, (stage_name,))


def get_position_value_by_id(year_label: int, position_type_id: int, classification_stage_id: int) -> float:
    """
    Return the value (in millions) recorded in commodity_position_values for the
    specified fiscal year, position_type_id, and classification_stage_id.

    Parameters
    ----------
    year_label : int
        Fiscal year label (e.g., 2019)
    position_type_id : int
        Identifier from position_type table
    classification_stage_id : int
        Identifier from classification_stage table
    """
    sql = (
        """
        SELECT cpv.value_in_millions
        FROM commodity_position_values cpv
        JOIN fiscal_year fy ON fy.id = cpv.fiscal_year_id
        WHERE fy.year_label = ?
          AND cpv.position_type_id = ?
          AND cpv.classification_stage_id = ?
        """
    )
    return _query_single_value(sql, (year_label, position_type_id, classification_stage_id))

##########################
# Convenience / Distractor #
##########################

def get_unallocated_reclassified_loss(year_label: int) -> float:
    """
    Return the net loss on commodity positions *while still in unallocated corporate items*.
    This is similar but NOT equivalent to the metric of interest for the final question.
    Provided mainly as a distractor.
    """
    stage_id = get_classification_stage_id("unallocated_corporate_items")
    pos_id = get_position_type_id("net_loss_reclassified")
    return get_position_value_by_id(year_label, pos_id, stage_id)


def compute_average(numbers: List[float]) -> float:
    """Compute the arithmetic mean of a non-empty list of floats."""
    if not numbers:
        raise ValueError("Cannot compute average of empty list")
    return sum(numbers) / len(numbers)
