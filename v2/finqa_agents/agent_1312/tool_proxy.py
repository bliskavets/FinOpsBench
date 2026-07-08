from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *domain* helper functions defined in ``tools_augmented.py`` as
HuggingFace *smolagents* tools so that ``agent_runner.py`` can import a single
TOOLS list and pass it to the LLM agent.

IMPORTANT:  *smolagents* relies on well-structured docstrings when converting a
Python callable into the JSON schema that is sent to the model.  Every
parameter **must** be documented inside an ``Args:`` (or ``Parameters``)
section.  The initial attempt missed some argument descriptions, which caused a
DocstringParsingException.  This version fixes that by providing complete
Google-style docstrings for every exported tool.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw, undecorated helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segment_codes,
    get_segment_full_name,
    list_metric_codes_for_segment,
    get_metric_description,
    list_years_for_segment_metric,
    get_metric_value,
    compute_arithmetic_mean,
    round_to_nearest_int,
    get_random_executive_comment,
)

###############################################################################
# Discovery utilities                                                         #
###############################################################################


@_make_tool
def list_segment_codes_tool() -> List[str]:
    """Return every business-segment short code stored in the database.

    Example output: ``["AERO", "MFC", "MST", …]``.

    Args:
        None
    Returns:
        List[str]: Alphabetically sorted list of 3-letter segment codes.
    """

    return list_segment_codes()


@_make_tool
def get_segment_full_name_tool(segment_code: str) -> Optional[str]:
    """Return the human-readable name for *segment_code*.

    Args:
        segment_code (str): Short identifier such as ``"MST"``.

    Returns:
        Optional[str]: Full segment name (e.g. *Mission Systems & Training*)
        or ``None`` if the code does not exist in the database.
    """

    return get_segment_full_name(segment_code)


@_make_tool
def list_metric_codes_for_segment_tool(segment_code: str) -> List[str]:
    """List all metric identifiers that exist for the given segment.

    Args:
        segment_code (str): Business-segment code to inspect (e.g. ``"MST"``).

    Returns:
        List[str]: Metric codes such as ``["OPER_PROF", "NET_SALES"]``.
    """

    return list_metric_codes_for_segment(segment_code)


@_make_tool
def get_metric_description_tool(metric_code: str) -> Optional[str]:
    """Return the long description text for *metric_code*.

    Args:
        metric_code (str): Identifier such as ``"OPER_PROF"``.

    Returns:
        Optional[str]: Human-readable description or ``None`` if unknown.
    """

    return get_metric_description(metric_code)


@_make_tool
def list_years_for_segment_metric_tool(segment_code: str, metric_code: str) -> List[int]:
    """Return fiscal years where *segment_code* / *metric_code* data exists.

    Args:
        segment_code (str): Segment short code (e.g. ``"MST"``).
        metric_code  (str): Metric identifier  (e.g. ``"OPER_PROF"``).

    Returns:
        List[int]: Sorted list of fiscal-year integers available in the DB.
    """

    return list_years_for_segment_metric(segment_code, metric_code)

###############################################################################
# Data-access utility                                                         #
###############################################################################


@_make_tool
def get_metric_value_tool(segment_code: str, metric_code: str, fiscal_year: int) -> Optional[float]:
    """Retrieve the numeric value for a (segment, metric, year) triple.

    Args:
        segment_code (str): Business segment (e.g. ``"MST"``).
        metric_code  (str): Metric identifier  (e.g. ``"OPER_PROF"``).
        fiscal_year  (int): Year of interest  (e.g. ``2012``).

    Returns:
        Optional[float]: Numeric value or ``None`` if the record is absent.
    """

    return get_metric_value(segment_code, metric_code, fiscal_year)

###############################################################################
# Convenience math helpers                                                   #
###############################################################################


@_make_tool
def compute_arithmetic_mean_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of a non-empty list of numbers.

    Args:
        values (List[float]): Sequence of numeric values.

    Returns:
        float: The average of *values*.
    """

    return compute_arithmetic_mean(values)


@_make_tool
def round_to_nearest_int_tool(value: float) -> int:
    """Round *value* to the nearest whole integer (Banker’s rounding).

    Args:
        value (float): Floating-point number to round.

    Returns:
        int: Rounded integer.
    """

    return round_to_nearest_int(value)

###############################################################################
# Distractor / flavour helper                                                #
###############################################################################


@_make_tool
def get_random_executive_comment_tool(fiscal_year: int) -> str:
    """Return a random executive comment for the supplied fiscal year.

    Args:
        fiscal_year (int): Year for which to fetch a comment.

    Returns:
        str: A free-text comment string (mostly irrelevant to calculations).
    """

    return get_random_executive_comment(fiscal_year)

###############################################################################
# Public export – the list imported by *agent_runner.py*                     #
###############################################################################

TOOLS = [
    list_segment_codes_tool,
    get_segment_full_name_tool,
    list_metric_codes_for_segment_tool,
    get_metric_description_tool,
    list_years_for_segment_metric_tool,
    get_metric_value_tool,
    compute_arithmetic_mean_tool,
    round_to_nearest_int_tool,
    get_random_executive_comment_tool,  # included as intentional distraction
]