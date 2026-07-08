from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions in ``tools_augmented.py`` as *smolagents* tools.
Each wrapper is decorated with ``@_make_tool`` so that smolagents can derive a
proper JSON schema for function-calling LLMs.  The wrappers are collected in
``TOOLS`` which is imported by ``agent_runner.py``.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying domain helpers (these never expose raw SQL).
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 keep logical grouping
    find_company_by_name,
    list_bond_issues_for_company,
    get_issue_total_amount,
    list_tranches_for_issue,
    filter_tranches_by_year,
    list_all_companies,
    list_issues_due_in_year,
)

###############################################################################
# 🛠️  Core tools – needed to reach the answer
###############################################################################


@_make_tool
def find_company_by_name_tool(partial_name: str) -> List[Dict[str, str]]:  # noqa: D401
    """Search for companies whose legal name contains *partial_name*.

    Args:
        partial_name: Case-insensitive substring to match against the
            ``companies.name`` column.

    Returns:
        A list of dicts where each element has keys ``company_id`` (int) and
        ``name`` (str).
    """

    return find_company_by_name(partial_name)


@_make_tool
def list_bond_issues_for_company_tool(company_id: int) -> List[Dict]:  # noqa: D401
    """Return every bond issue (series) belonging to *company_id*.

    Args:
        company_id: Primary key of the desired company in ``companies``.

    Returns:
        A list of dicts with keys ``issue_id`` (int), ``series_name`` (str),
        ``issued_date`` (str) and ``total_amount_thousand`` (int).
    """

    return list_bond_issues_for_company(company_id)


@_make_tool
def get_issue_total_amount_tool(issue_id: int) -> int:  # noqa: D401
    """Get the face value (in thousands USD) of a specific bond *issue_id*.

    Args:
        issue_id: Primary key in the ``bond_issues`` table.

    Returns:
        Total amount expressed in **thousands of US dollars**.
    """

    return get_issue_total_amount(issue_id)


@_make_tool
def list_tranches_for_issue_tool(issue_id: int) -> List[Dict]:  # noqa: D401
    """List every tranche associated with a particular *issue_id*.

    Args:
        issue_id: Primary key of the parent bond issue.

    Returns:
        Each dict contains ``tranche_id`` (int), ``tranche_name`` (str),
        ``interest_rate`` (float), ``due_year`` (int) and ``amount_thousand``
        (int).
    """

    return list_tranches_for_issue(issue_id)


# NOTE 🚧
# The original wrapper typed ``tranches`` as ``List[Dict[str, Any]]`` which led
# smolagents -> OpenAI JSON-schema conversion to emit an invalid ``any`` type.
# Re-typing the parameter as ``List[dict]`` avoids that while still conveying
# that a list of objects is expected.
@_make_tool
def filter_tranches_by_year_tool(tranches: List[dict], year: int) -> List[dict]:  # noqa: D401
    """Filter *tranches* so that only those maturing in *year* remain.

    Args:
        tranches: A list of tranche dictionaries (typically the output of
            ``list_tranches_for_issue_tool``).
        year: Calendar year to retain.

    Returns:
        A sub-list containing only the tranches whose ``due_year`` equals
        *year*.
    """

    return filter_tranches_by_year(tranches, year)

###############################################################################
# 🛠️  Supplementary / distractor tools – not required for the optimal plan
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:  # noqa: D401
    """Return the legal names of **all** companies in the database.

    Returns:
        Alphabetically sorted list of company names.
    """

    return list_all_companies()


@_make_tool
def list_issues_due_in_year_tool(year: int) -> List[Dict]:  # noqa: D401
    """Return bond issues that have at least one tranche maturing in *year*.

    Args:
        year: Calendar year (e.g., 2025) used as filter.

    Returns:
        List of dicts with keys ``issue_id`` (int), ``company_name`` (str),
        ``series_name`` (str) and ``total_amount_thousand`` (int).
    """

    return list_issues_due_in_year(year)

###############################################################################
# 📦  Aggregate the wrappers so that ``agent_runner.py`` can import them.
###############################################################################

TOOLS = [
    # Core tools
    find_company_by_name_tool,
    list_bond_issues_for_company_tool,
    get_issue_total_amount_tool,
    list_tranches_for_issue_tool,
    filter_tranches_by_year_tool,
    # Distractors
    list_all_companies_tool,
    list_issues_due_in_year_tool,
]
