from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the augmented finance-domain helpers as *smol-agents* tools that the
`agent_runner.py` script can import.

The file fulfils three requirements:
  1.  It makes sure the synthetic SQLite database **exists** before any tool
      touches it (the generator is idempotent, so recreating the DB is safe).
  2.  It wraps every relevant helper from ``tools_augmented.py`` with
      the ``@smolagents.tools.tool`` decorator so that the LLM can invoke them
      via the standard JSON-tool-calling protocol.
  3.  It publishes a list called ``TOOLS`` that contains all wrapped tool
      objects – exactly what ``agent_runner.py`` expects.
"""

from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# 0️⃣  Ensure the augmented SQLite DB exists BEFORE we import any tool helpers
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import generate_db as _generate_db

_generate_db(Path("synthetic_finance.db"))  # idempotent – safe to call

# ---------------------------------------------------------------------------
# 1️⃣  Import low-level helper functions that actually talk to the database
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_alias_to_canonical,
    get_metric_dollar_change,
    get_metric_half_percent_change,
    get_metric_yearly_amount,
    list_metrics_in_group,
    list_all_groups,
    get_random_metric_from_group,
)

# ---------------------------------------------------------------------------
# 2️⃣  Wrap each helper with the @_make_tool decorator
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool


@_make_tool
def resolve_alias_to_canonical_tool(alias: str) -> str:
    """Convert an *alias* into the canonical metric name stored in the DB.

    Args:
        alias: A non-canonical label such as ``"cg_distributions"``.

    Returns:
        The canonical metric name, e.g. ``"capital_gain_distributions_received"``.
    """
    return resolve_alias_to_canonical(alias)


@_make_tool
def get_metric_dollar_change_tool(metric_name: str, year_from: int, year_to: int) -> float:
    """Return the signed *dollar* change for a metric between two years.

    Args:
        metric_name: Canonical metric name (obtainable via
            ``resolve_alias_to_canonical_tool``).
        year_from: Earlier fiscal year (e.g., 2007).
        year_to:   Later fiscal year   (e.g., 2008).

    Returns:
        Dollar change (millions); positive → increase, negative → decrease.
    """
    return get_metric_dollar_change(metric_name, year_from, year_to)


@_make_tool
def get_metric_half_percent_change_tool(metric_name: str, year_from: int, year_to: int) -> float:
    """Return *half* of the absolute percentage change shown in the report.

    Args:
        metric_name: Canonical metric name.
        year_from:   Earlier fiscal year.
        year_to:     Later fiscal year.

    Returns:
        Half of the absolute percent change (non-negative float).
    """
    return get_metric_half_percent_change(metric_name, year_from, year_to)


@_make_tool
def get_metric_yearly_amount_tool(metric_name: str, year: int) -> float:
    """Fetch the absolute reported amount for a metric and year.

    Args:
        metric_name: Canonical metric name.
        year:        Fiscal year of interest.

    Returns:
        Amount reported (millions of USD).
    """
    return get_metric_yearly_amount(metric_name, year)


# ------------------------------ Exploratory tools -----------------------------


@_make_tool
def list_metrics_in_group_tool(group_name: str) -> List[str]:
    """List all canonical metric names that belong to *group_name*.

    Args:
        group_name: Name of a metric group (see ``list_all_groups_tool``).

    Returns:
        Alphabetically sorted list of canonical metric names.
    """
    return list_metrics_in_group(group_name)


@_make_tool
def list_all_groups_tool() -> List[str]:
    """Return every metric-group name present in the database.

    Args:
        None

    Returns:
        Alphabetically sorted list of group names.
    """
    return list_all_groups()


@_make_tool
def get_random_metric_from_group_tool(group_name: str) -> str:
    """Pick a random metric from *group_name* (mostly a distraction).

    Args:
        group_name: Name of the metric group.

    Returns:
        A single canonical metric name chosen at random.
    """
    return get_random_metric_from_group(group_name)


# ---------------------------------------------------------------------------
# 3️⃣  Public list of tool objects expected by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    resolve_alias_to_canonical_tool,
    get_metric_dollar_change_tool,
    get_metric_half_percent_change_tool,
    get_metric_yearly_amount_tool,
    list_metrics_in_group_tool,
    list_all_groups_tool,
    get_random_metric_from_group_tool,
]
