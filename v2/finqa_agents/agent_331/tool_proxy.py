from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper around the helper functions found in ``tools_augmented.py`` so
that they can be used by a *smolagents* ``ToolCallingAgent``.

Each helper is decorated with ``@smolagents.tools.tool`` which turns the
function into a JSON-schema aware *tool* that the agent can invoke.  In order
for *smolagents* to successfully build the JSON schema, **every argument must
be documented in the docstring**.  The initial version of this file missed a
parameter description and therefore raised a
``DocstringParsingException``.  This version fixes that issue.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_rating_bucket_id,
    get_calendar_year_id,
    get_exposure_net_usd,
    get_year_total_exposure_usd,
    list_rating_buckets_by_class,
    list_commentary_notes,
    get_exposure_by_bucket_name,
)

###############################################################################
# 🛠️  Core numeric retrieval tools                                           #
###############################################################################


@_make_tool
def get_rating_bucket_id_tool(bucket_name: str) -> int:
    """Return the *internal* database ID for a ratings bucket.

    Args:
        bucket_name: Full textual description of the bucket,
            e.g. ``"a+/a1 to a-/a3"``.

    Returns:
        The primary-key value from the ``rating_buckets`` table.
    """

    return get_rating_bucket_id(bucket_name)


@_make_tool
def get_calendar_year_id_tool(year_int: int) -> int:
    """Return the *internal* database ID for a calendar year.

    Args:
        year_int: Four-digit calendar year such as ``2014``.

    Returns:
        The primary-key value from the ``calendar_years`` table.
    """

    return get_calendar_year_id(year_int)


@_make_tool
def get_exposure_net_usd_tool(rating_bucket_id: int, calendar_year_id: int) -> int:
    """Return the exposure net of collateral for a bucket/year pair.

    Args:
        rating_bucket_id: ID obtained from :pyfunc:`get_rating_bucket_id_tool`.
        calendar_year_id: ID obtained from :pyfunc:`get_calendar_year_id_tool`.

    Returns:
        Exposure amount expressed in *USD millions*.
    """

    return get_exposure_net_usd(rating_bucket_id, calendar_year_id)


@_make_tool
def get_year_total_exposure_usd_tool(calendar_year_id: int) -> int:
    """Return the *total* exposure net of collateral for a given year.

    Args:
        calendar_year_id: Internal identifier for the calendar year.

    Returns:
        Total exposure expressed in *USD millions*.
    """

    return get_year_total_exposure_usd(calendar_year_id)

###############################################################################
# 🔍  Discovery / convenience tools                                          #
###############################################################################


@_make_tool
def list_rating_buckets_by_class_tool(broad_class: str) -> List[str]:
    """List all rating buckets that belong to a *broad* ratings class.

    Args:
        broad_class: Broad class descriptor such as ``"investment grade"`` or
            ``"speculative"``.

    Returns:
        A list of bucket names (strings) that fall under the requested class.
    """

    return list_rating_buckets_by_class(broad_class)


@_make_tool
def list_commentary_notes_tool(limit: int = 5) -> List[str]:
    """Return informational commentary notes stored in the database.

    Args:
        limit: Maximum number of notes to return.  The default of ``5`` mirrors
            the behaviour of the underlying helper.

    Returns:
        A list of commentary strings.  These notes are *not* required to answer
        the user’s question but can provide contextual colour.
    """

    return list_commentary_notes(limit)


@_make_tool
def get_exposure_by_bucket_name_tool(year: int, bucket_name: str) -> int:
    """Convenience one-hop wrapper that fetches exposure by *name*.

    Args:
        year: Calendar year, e.g. ``2014``.
        bucket_name: Full textual rating bucket description.

    Returns:
        Exposure amount in *USD millions* for the specified bucket and year.
    """

    return get_exposure_by_bucket_name(year, bucket_name)

###############################################################################
# 📜  Export list consumed by ``agent_runner.py``                             #
###############################################################################

TOOLS = [
    get_rating_bucket_id_tool,
    get_calendar_year_id_tool,
    get_exposure_net_usd_tool,
    get_year_total_exposure_usd_tool,
    list_rating_buckets_by_class_tool,
    list_commentary_notes_tool,
    get_exposure_by_bucket_name_tool,
]
