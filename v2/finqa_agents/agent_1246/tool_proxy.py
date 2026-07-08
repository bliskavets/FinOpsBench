from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Exports a *TOOLS* list compatible with ``agent_runner.py``.
Each entry is a callable decorated with ``@tool`` from the *smolagents*
package (or a no-op fallback if the library is not installed).

The only change compared with the earlier version is that the
``totalize_debt_tool`` signature has been simplified so that the automatic
JSON schema produced by *smolagents* is **valid** for OpenAI’s function-
calling API.  The previous annotation used ``List[Tuple[str, float]]`` which
caused the generated schema to omit the required ``items`` field, leading to
an HTTP-400 error.  We now annotate the parameter as ``List[float]`` (an
array of numbers) and make the implementation flexible enough to also accept
other iterable structures that the LLM might pass (e.g., lists of
``(name, amount)`` pairs, dictionaries, etc.).
"""

from typing import List, Tuple, Dict, Any

from tools_augmented import (
    get_company_id,
    fetch_debt_components,
    totalize_debt,
    compute_percentage_change,
    list_instruments,
    average_coupon_for_company,
)

# ---------------------------------------------------------------------------
# Attempt to import the real decorator from *smolagents*.  If the library is
# absent (e.g., static-analysis environments), fall back to a pass-through
# decorator so that ``import tool_proxy`` still succeeds.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except Exception:  # pragma: no cover – graceful degradation

    def _make_tool(func):  # type: ignore
        return func


# ---------------------------------------------------------------------------
# Core tools required to solve the task
# ---------------------------------------------------------------------------


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier for *company_name*.

    Args:
        company_name: Full legal company name (case-insensitive), e.g. ``"Aon plc"``.

    Returns:
        The integer ``company_id`` stored in the database.  Raises ``ValueError``
        if the company is not found or if the query is ambiguous.
    """

    return get_company_id(company_name)


@_make_tool
def fetch_debt_components_tool(company_id: int, fiscal_year: int) -> List[Tuple[str, float]]:  # noqa: E501
    """Retrieve individual debt components for *company_id* & *fiscal_year*.

    Args:
        company_id: Numeric identifier obtained via ``get_company_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. ``2015``).

    Returns:
        A list of ``(component_name, amount_mil)`` tuples where ``amount_mil`` is
        expressed in **millions** of USD.
    """

    return fetch_debt_components(company_id, fiscal_year)


@_make_tool
def totalize_debt_tool(components: List[float]) -> float:  # type: ignore[D401]
    """Aggregate *components* to a single **total debt** figure.

    The parameter is typed as ``List[float]`` solely to produce a valid JSON
    schema for OpenAI function-calling.  The implementation itself is tolerant
    and will also accept more complex structures such as a list of
    ``(name, amount)`` pairs or dictionaries that contain an ``amount`` field.

    Args:
        components: An iterable representing debt component figures.  Each
            element can be:
              • a *float* (already the raw amount),
              • a two-item sequence where the **second** element is the amount,
              • a mapping whose value can be accessed via the key
                ``"amount_mil"``.

    Returns:
        Total debt expressed in millions of USD as a ``float``.
    """

    # Fast-path: already a list/tuple of pure numbers -----------------------
    if all(isinstance(x, (int, float)) for x in components):
        return sum(float(x) for x in components)

    # Otherwise, attempt to extract the numeric amount from each element ----
    extracted: List[float] = []
    for item in components:  # type: ignore[assignment]
        if isinstance(item, (int, float)):
            extracted.append(float(item))
        elif isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[1], (int, float)):
            extracted.append(float(item[1]))
        elif isinstance(item, dict):
            # Common key used in ``tools_augmented.list_instruments`` outputs
            for key in ("amount", "amount_mil", "value"):
                if key in item and isinstance(item[key], (int, float)):
                    extracted.append(float(item[key]))
                    break
        else:
            raise TypeError(
                "Unable to interpret component entry: %r (expected float, sequence, or mapping)" % item
            )

    return sum(extracted)


@_make_tool
def compute_percentage_change_tool(current_value: float, previous_value: float) -> float:  # noqa: E501
    """Compute the percentage change from ``previous_value`` to ``current_value``.

    Args:
        current_value: Newer period figure.
        previous_value: Comparison period figure.

    Returns:
        The raw (un-rounded) percentage change as a ``float``.
    """

    return compute_percentage_change(current_value, previous_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def list_instruments_tool(company_id: int, fiscal_year: int) -> List[Dict[str, Any]]:  # noqa: E501
    """Return instrument details for the specified company & year.

    Args:
        company_id: Numeric company identifier.
        fiscal_year: Four-digit fiscal year.

    Returns:
        A list of dictionaries with keys ``name``, ``coupon_pct``,
        ``maturity_year`` and ``amount_mil``.
    """

    return list_instruments(company_id, fiscal_year)


@_make_tool
def average_coupon_for_company_tool(company_id: int) -> float:
    """Compute the mean coupon rate across all recorded instruments.

    Args:
        company_id: Numeric identifier for the target company.

    Returns:
        Average coupon percentage as a ``float``.
    """

    return average_coupon_for_company(company_id)


# ---------------------------------------------------------------------------
# Public export – *agent_runner.py* imports this constant directly
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_id_tool,
    fetch_debt_components_tool,
    totalize_debt_tool,
    compute_percentage_change_tool,
    list_instruments_tool,          # noise
    average_coupon_for_company_tool,  # noise
]
