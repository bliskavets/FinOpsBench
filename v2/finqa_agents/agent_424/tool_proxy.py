from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the same helper functions found in ``tools_augmented.py`` as
*smolagents*-compatible tools.

The *smolagents.tools.tool* decorator inspects the Google-style docstring of
each function to build a JSON schema.  **Every** argument therefore **must** be
listed under an ``Args:`` section and the return value under ``Returns:``,
otherwise an exception is raised during import (see the original traceback).

This file also (re)creates the augmented SQLite database on import so the
schema is guaranteed to be up-to-date before any query is executed.
"""

###############################################################################
# Ensure the augmented database exists                                        #
###############################################################################

from typing import List
import os

DB_PATH = os.environ.get("SYNTH_DB_PATH", "synthetic_finance.db")

# Rebuild DB every import – idempotent and keeps schema fresh.
try:
    from synthetic_db_generator_augmented import generate_database

    generate_database(DB_PATH)
except Exception:  # pragma: no cover – problems will surface on tool use
    pass

###############################################################################
# Import raw helper functions                                                 #
###############################################################################

from tools_augmented import (
    list_years_in_range,
    list_non_us_subsidiary_ids,
    list_us_subsidiary_ids,
    get_earnings_for_subsidiary_year,
    get_country_name_for_subsidiary,
    compute_average_millions,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Wrap helpers with rich docstrings                                           #
###############################################################################


@_make_tool
def list_years_in_range_tool(start_year: int, end_year: int) -> List[int]:
    """Return fiscal years with undistributed-earnings records.

    Args:
        start_year: The first fiscal year of interest (inclusive).
        end_year:   The last fiscal year of interest (inclusive).

    Returns:
        A list of years – sorted in ascending order – for which at least one
        undistributed-earnings entry exists in the database within the given
        range.
    """

    return list_years_in_range(start_year, end_year)


@_make_tool
def list_non_us_subsidiary_ids_tool() -> List[int]:
    """Return IDs of active subsidiaries whose country is *not* the U.S.

    Args:
        None

    Returns:
        A list of integer subsidiary IDs representing non-U.S. entities.
    """

    return list_non_us_subsidiary_ids()


@_make_tool
def list_us_subsidiary_ids_tool() -> List[int]:
    """Return IDs of active U.S. subsidiaries (mostly a decoy).

    Args:
        None

    Returns:
        A list of integer subsidiary IDs whose country **is** the United
        States.
    """

    return list_us_subsidiary_ids()


@_make_tool
def get_earnings_for_subsidiary_year_tool(subsidiary_id: int, year: int) -> float:
    """Fetch undistributed earnings (in millions) for one subsidiary/year.

    Args:
        subsidiary_id: The integer ID of the subsidiary.
        year:           Fiscal year for which to retrieve the earnings figure.

    Returns:
        Undistributed earnings expressed in **millions of U.S. dollars**.
    """

    return get_earnings_for_subsidiary_year(subsidiary_id, year)


@_make_tool
def get_country_name_for_subsidiary_tool(subsidiary_id: int) -> str:
    """Return the country name for the specified subsidiary.

    Args:
        subsidiary_id: The integer ID of the subsidiary.

    Returns:
        The full country name (e.g., "Canada", "Germany").
    """

    return get_country_name_for_subsidiary(subsidiary_id)


@_make_tool
def compute_average_millions_tool(values: List[float]) -> float:
    """Compute an arithmetic mean and round to one decimal place.

    Args:
        values: A list of numerical values expressed in millions of USD.

    Returns:
        The average of *values*, rounded to one decimal place (still in
        millions of USD).
    """

    return compute_average_millions(values)

###############################################################################
# Public list imported by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_years_in_range_tool,
    list_non_us_subsidiary_ids_tool,
    list_us_subsidiary_ids_tool,
    get_earnings_for_subsidiary_year_tool,
    get_country_name_for_subsidiary_tool,
    compute_average_millions_tool,
]
