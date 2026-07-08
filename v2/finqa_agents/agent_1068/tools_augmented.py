"""tools_augmented.py
---------------------------------------------------------------------
High-level helper functions ("tools") designed for the *augmented* finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

Design notes
============
1. We expose generic inspection helpers – e.g. to list the metric types that
   exist in the DB – so that an agent cannot rely on hard-coded knowledge.
2. To obtain a *cumulative total return* value the agent has to:
     a. Discover the metric-type code that corresponds to that concept.
     b. Discover which years have data for the target entities *and* that
        metric code.
     c. Fetch the value for the latest common year.
3. Several convenience helpers expose irrelevant information (dividend yield,
   P/E ratio, etc.) to act as distractors.
---------------------------------------------------------------------"""
from __future__ import annotations

import os
import re
import sqlite3
from typing import Dict, List, Tuple, Union


_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ------------------------------------------------------------------
# Internal helpers
# ------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Cannot locate database at '{_DB_PATH}'. Did you run the DB "
            "generator?"
        )
    # open as read-only via URI for safety
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _fetchall(query: str, params: Tuple[Union[str, int], ...] = ()) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ------------------------------------------------------------------
# Exposed – entity & metric discovery
# ------------------------------------------------------------------

def list_entities() -> List[str]:
    """Return every entity name present in the database (sorted A->Z)."""
    rows = _fetchall("SELECT name FROM entities ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_metric_types() -> Dict[str, str]:
    """Return a mapping {metric_code -> human_description}."""
    rows = _fetchall("SELECT code, description FROM metric_types;")
    return {code: desc for code, desc in rows}


def find_metric_codes_by_keyword(keyword: str, case_sensitive: bool = False) -> List[str]:
    """Return metric-type *codes* whose *description* contains the keyword."""
    metric_map = list_metric_types()
    out: List[str] = []
    flags = 0 if case_sensitive else re.IGNORECASE
    pattern = re.compile(re.escape(keyword), flags)
    for code, desc in metric_map.items():
        if pattern.search(desc):
            out.append(code)
    return out

# ------------------------------------------------------------------
# Exposed – time-series helpers
# ------------------------------------------------------------------

def get_years_with_metric(entity: str, metric_code: str) -> List[int]:
    """List all years for which *entity* has observations for *metric_code*."""
    rows = _fetchall(
        """
        SELECT pm.year
          FROM performance_metrics pm
          JOIN entities       e  ON e.id  = pm.entity_id
          JOIN metric_types   mt ON mt.id = pm.metric_type_id
         WHERE LOWER(e.name) = LOWER(?)
           AND mt.code       = ?
      ORDER BY pm.year ASC;
        """,
        (entity, metric_code),
    )
    return [r[0] for r in rows]


def get_metric_value(entity: str, metric_code: str, year: int) -> float:
    """Retrieve the *value* for an (entity, metric, year) triple."""
    rows = _fetchall(
        """
        SELECT pm.value
          FROM performance_metrics pm
          JOIN entities     e  ON e.id  = pm.entity_id
          JOIN metric_types mt ON mt.id = pm.metric_type_id
         WHERE LOWER(e.name) = LOWER(?)
           AND mt.code       = ?
           AND pm.year       = ?;
        """,
        (entity, metric_code, year),
    )
    if not rows:
        raise ValueError(
            f"No value found for entity='{entity}', metric='{metric_code}', year={year}."
        )
    return float(rows[0][0])


# ------------------------------------------------------------------
# Convenience wrappers for *specific* metrics (some are distractors)
# ------------------------------------------------------------------

def get_cumulative_total_return(entity: str, year: int) -> float:
    """Shortcut wrapper around `get_metric_value` for cumulative total return."""
    return get_metric_value(entity, "cumulative_total_return", year)


def get_dividend_yield(entity: str, year: int) -> float:
    """Return annual dividend yield (%) –
    provided mostly as *noise* for the main task.
    """
    return get_metric_value(entity, "dividend_yield", year)


def get_pe_ratio(entity: str, year: int) -> float:
    """Return P/E ratio – another distractor metric."""
    return get_metric_value(entity, "pe_ratio", year)


# ------------------------------------------------------------------
# Utility helper (could be useful but not strictly necessary)
# ------------------------------------------------------------------

def latest_common_year(entity_a: str, entity_b: str, metric_code: str) -> int:
    """Return the *most recent* year for which **both** entities have data
    for *metric_code*.
    """
    years_a = set(get_years_with_metric(entity_a, metric_code))
    years_b = set(get_years_with_metric(entity_b, metric_code))
    common_years = sorted(years_a & years_b)
    if not common_years:
        raise RuntimeError(
            f"Entities '{entity_a}' and '{entity_b}' have no overlapping years for metric '{metric_code}'."
        )
    return common_years[-1]
