from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
through the `@tool` decorator shipped with HuggingFace *smolagents* so that
`agent_runner.py` can feed them to a `ToolCallingAgent`.

Every public function in *tools_augmented.py* is wrapped one-for-one – no extra
logic is added here.  The resulting `TOOLS` list therefore represents **the
complete interface** an autonomous agent is allowed to call when reasoning
about the benchmark question.
"""

from typing import List, Dict

# ---------------------------------------------------------------------------
# Import the raw (unwrapped) domain functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_calendar_years,
    get_year_id,
    get_quarterly_catastrophe_losses,
    sum_numbers,
    compute_difference,
    convert_millions_to_thousands,
    # Distractors -----------------------------------------------------------
    list_available_kpis,
    get_financial_kpi,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
# Import the *smolagents* decorator.  Provide a lightweight fallback so the
# module stays import-able even when smolagents is absent (e.g., during local
# static analysis).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – offline / CI environments

    class _DummyTool:  # pylint: disable=too-few-public-methods
        """Tiny replacement for smolagents.Tool so import does not fail."""

        def __init__(self, fn):
            self.fn = fn
            self.name = fn.__name__
            self.description = fn.__doc__ or ""

        def __call__(self, *args, **kwargs):  # noqa: D401
            return self.fn(*args, **kwargs)

    def _make_tool(fn):  # noqa: D401 – mimic decorator semantics
        return _DummyTool(fn)

# ---------------------------------------------------------------------------
# Core tools – actually needed to solve the benchmark
# ---------------------------------------------------------------------------

@_make_tool
def list_calendar_years_tool() -> List[int]:
    """Return all calendar years for which *any* data exists.

    Args:
        None.

    Returns:
        A list of calendar years (ascending order).
    """
    return list_calendar_years()


@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Translate a *calendar year* to its surrogate identifier.

    Args:
        calendar_year: Four-digit integer such as ``2017``.

    Returns:
        Primary-key integer of the ``years`` table corresponding to
        *calendar_year*.
    """
    return get_year_id(calendar_year)


@_make_tool
def get_quarterly_catastrophe_losses_tool(year_id: int) -> List[float]:  # type: ignore[type-arg]
    """Fetch the four quarterly catastrophe losses for a given year.

    Args:
        year_id: Surrogate key obtained from :pyfunc:`get_year_id_tool`.

    Returns:
        A list of **four** floats (one per quarter) representing catastrophe
        losses in USD *millions*.
    """
    return get_quarterly_catastrophe_losses(year_id)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:  # type: ignore[type-arg]
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: List of numeric values to be added together.

    Returns:
        Arithmetic sum of ``values``.
    """
    return sum_numbers(values)


@_make_tool
def compute_difference_tool(value_a: float, value_b: float) -> float:
    """Compute ``value_a – value_b``.

    Args:
        value_a: The minuend (first operand).
        value_b: The subtrahend (second operand).

    Returns:
        The arithmetic difference ``value_a - value_b``.
    """
    return compute_difference(value_a, value_b)


@_make_tool
def convert_millions_to_thousands_tool(value_millions: float) -> float:
    """Convert a monetary amount from *millions* of USD to *thousands* of USD.

    Args:
        value_millions: Amount expressed in millions of USD.

    Returns:
        The same amount expressed in thousands of USD (×1,000).
    """
    return convert_millions_to_thousands(value_millions)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools – **not required** for the optimal plan
# ---------------------------------------------------------------------------

@_make_tool
def list_available_kpis_tool() -> List[str]:
    """Return distinct KPI names present in the *financial_kpi* table.

    Args:
        None.

    Returns:
        A list of KPI name strings (e.g., ``"combined_ratio"``).
    """
    return list_available_kpis()


@_make_tool
def get_financial_kpi_tool(year: int, kpi_name: str) -> float:
    """Return the numeric value of a financial KPI for a specific year.

    Args:
        year: Calendar year as four-digit integer (e.g., ``2015``).
        kpi_name: Name of the KPI exactly as returned by
            :pyfunc:`list_available_kpis_tool`.

    Returns:
        KPI value (``float``).
    """
    return get_financial_kpi(year, kpi_name)


@_make_tool
def get_fx_rate_tool(from_ccy: str, to_ccy: str, year: int) -> float:
    """Return the FX rate for a currency pair in a particular year.

    Args:
        from_ccy: ISO 4217 code of the *base* currency (e.g., ``"USD"``).
        to_ccy:   ISO 4217 code of the *quote* currency (e.g., ``"EUR"``).
        year:     Calendar year as four-digit integer.

    Returns:
        Mid-market FX rate (``float``).
    """
    return get_fx_rate(from_ccy, to_ccy, year)

# ---------------------------------------------------------------------------
# Public aggregate – the exact list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_calendar_years_tool,
    get_year_id_tool,
    get_quarterly_catastrophe_losses_tool,
    sum_numbers_tool,
    compute_difference_tool,
    convert_millions_to_thousands_tool,
    list_available_kpis_tool,
    get_financial_kpi_tool,
    get_fx_rate_tool,
]
