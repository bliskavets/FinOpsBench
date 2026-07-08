from __future__ import annotations

"""tool_proxy.py – wraps the helper functions found in tools_augmented.py with
smolagents‐compatible decorators so that `agent_runner.py` can import a ready-
made list named `TOOLS`.

The *smolagents* library is strict about docstrings: every parameter that
appears in the signature **must** be documented in an "Args:" section (and the
return value in a "Returns:" section).  The previous version omitted these
sections which caused JSON-schema generation to fail.  This file rectifies that
issue by providing complete Google-style docstrings for every wrapper.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_repurchase_program_replacements,
    get_program_details,
    get_board_meeting_date,
    get_board_meeting_year,
    get_program_id_by_meeting_year,
    get_authorization_cap_by_program_id,
)

###############################################################################
# Wrapped tool functions (all with fully-specified docstrings)                #
###############################################################################


@_make_tool
def list_repurchase_program_replacements_tool() -> List[Dict[str, str]]:
    """Return every replacement link between share-repurchase programmes.

    Args:
        None
    Returns:
        A list where each element is a dictionary containing the keys
        ``old_program_id``, ``new_program_id`` and ``link_date`` (all strings).
    """

    return list_repurchase_program_replacements()


@_make_tool
def get_program_details_tool(program_id: int) -> Optional[Dict[str, str]]:
    """Return details of a single repurchase programme.

    Args:
        program_id: Primary-key that identifies the programme in the database.

    Returns:
        A dictionary describing the programme (keys include
        ``board_meeting_id``, ``authorization_cap``, ``currency``, ``status``
        and ``program_id``) or ``None`` if the id does not exist.
    """

    return get_program_details(program_id)


@_make_tool
def get_board_meeting_date_tool(meeting_id: int) -> Optional[str]:
    """Return the full calendar date of a board meeting.

    Args:
        meeting_id: Primary-key of the board meeting whose date is requested.

    Returns:
        ISO-formatted date string (``YYYY-MM-DD``) or ``None`` if the meeting
        id is invalid.
    """

    return get_board_meeting_date(meeting_id)


@_make_tool
def get_board_meeting_year_tool(meeting_id: int) -> Optional[int]:
    """Return the *year* component of a board-meeting date.

    Args:
        meeting_id: Primary-key of the board meeting whose year is requested.

    Returns:
        The four-digit year as an ``int`` (e.g., 2016) or ``None`` if the id is
        invalid.
    """

    return get_board_meeting_year(meeting_id)


@_make_tool
def get_program_id_by_meeting_year_tool(year: int) -> List[int]:
    """Return programme IDs whose board meeting took place in a given year.

    Args:
        year: Four-digit calendar year to filter by (e.g., 2014).

    Returns:
        A list of programme primary-keys (``int``) that satisfy the criterion.
    """

    return get_program_id_by_meeting_year(year)


@_make_tool
def get_authorization_cap_by_program_id_tool(program_id: int) -> Optional[float]:
    """Return the authorised repurchase cap for a programme.

    Args:
        program_id: Primary-key that identifies the programme.

    Returns:
        The authorised cap expressed in **billions** of USD, or ``None`` if the
        programme does not exist.
    """

    return get_authorization_cap_by_program_id(program_id)


###############################################################################
# Exported registry – imported by `agent_runner.py`                           #
###############################################################################

TOOLS = [
    list_repurchase_program_replacements_tool,
    get_program_details_tool,
    get_board_meeting_date_tool,
    get_board_meeting_year_tool,
    get_program_id_by_meeting_year_tool,
    get_authorization_cap_by_program_id_tool,
]
