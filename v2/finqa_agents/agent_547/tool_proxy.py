from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the helpers implemented in ``tools_augmented.py`` as *smolagents* tools
so that they can be consumed from ``agent_runner.py``.

The `agent_runner.py` script expects the *final* answer returned by the
``ToolCallingAgent`` to be a *string* – it blindly calls ``.strip()`` on it.
However, an LLM might well decide to output a numeric type (``int``/``float``)
when asked for a monetary amount.  That would make the runner crash with
``AttributeError: 'float' object has no attribute 'strip'``.

To insulate the runner from such type issues **without modifying the runner
itself**, we monkey-patch ``ToolCallingAgent.run`` **at import-time** so that
its return value is always coerced to ``str``.

After applying the patch, we expose exactly the same wrappers as defined in
``agent.py`` and export them in the expected ``TOOLS`` list.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent as _ToolCallingAgent

# ────────────────────────────────────────────────────────────────────────────
# Patch ToolCallingAgent.run  ➜  always return string output
# ────────────────────────────────────────────────────────────────────────────

if not getattr(_ToolCallingAgent, "_stringified_output_patch", False):
    _orig_run = _ToolCallingAgent.run  # keep original implementation

    def _run_with_string_output(self, *args, **kwargs):  # type: ignore[override]
        """Wrapper around the original ``run`` that stringifies ``result.output``."""
        result = _orig_run(self, *args, **kwargs)
        # Ensure the runner can safely call ``.strip()``
        try:
            result.output = str(result.output)
        except Exception:  # pragma: no cover – very defensive
            pass
        return result

    _ToolCallingAgent.run = _run_with_string_output  # type: ignore[assignment]
    _ToolCallingAgent._stringified_output_patch = True  # type: ignore[attr-defined]

# ────────────────────────────────────────────────────────────────────────────
# Domain-specific helpers imported from the synthetic environment
# ────────────────────────────────────────────────────────────────────────────

from tools_augmented import (
    list_commitment_categories,
    list_years_for_category,
    get_commitment_amount_millions,
    get_total_letters_and_surety_millions,
    get_aggregate_guarantees_millions,
    convert_millions_to_dollars,
    list_decoy_categories,
    get_decoy_total_millions,
)

# ────────────────────────────────────────────────────────────────────────────
# Tool wrappers – each simply forwards to the underlying helper
# ────────────────────────────────────────────────────────────────────────────


@_make_tool
def list_commitment_categories_tool() -> List[str]:
    """Return every commitment category present in the synthetic database.

    Returns:
        A list of commitment-category names (e.g. ``["letters_of_credit", ...]``).
    """

    return list_commitment_categories()


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """Return fiscal years that contain an amount for *category_name*.

    Args:
        category_name: Commitment-category name (for example ``"letters_of_credit"``).

    Returns:
        Sorted list of fiscal years for which *category_name* has data.
    """

    return list_years_for_category(category_name)


@_make_tool
def get_commitment_amount_millions_tool(year: int, category_name: str) -> Optional[float]:
    """Retrieve the amount (in millions USD) for *category_name* in *year*.

    Args:
        year: Fiscal year (e.g. ``2011``).
        category_name: Commitment category whose amount is requested.

    Returns:
        Amount expressed in millions of USD, or ``None`` if no record exists.
    """

    return get_commitment_amount_millions(year, category_name)


@_make_tool
def get_total_letters_and_surety_millions_tool(year: int) -> Optional[float]:
    """Return letters-of-credit + surety-bonds for *year* (millions USD).

    Args:
        year: Fiscal year of interest.

    Returns:
        Combined amount (in millions) or ``None`` if either component is missing.
    """

    return get_total_letters_and_surety_millions(year)


@_make_tool
def get_aggregate_guarantees_millions_tool(year: int) -> Optional[float]:
    """Return domestic + international guarantees for *year* (millions USD).

    Args:
        year: Fiscal year for which the aggregated guarantees are requested.

    Returns:
        Sum of domestic and international guarantees (millions USD) or ``None``
        if data for one of the components is missing.
    """

    return get_aggregate_guarantees_millions(year)


@_make_tool
def convert_millions_to_dollars_tool(amount_millions: float) -> float:
    """Convert *amount_millions* into ordinary dollars.

    Args:
        amount_millions: Amount expressed in millions of USD.

    Returns:
        The same amount expressed in whole dollars (``amount_millions * 1_000_000``).
    """

    return convert_millions_to_dollars(amount_millions)


# ─── Decoy helpers – exposed for completeness ──────────────────────────────


@_make_tool
def list_decoy_categories_tool() -> List[str]:
    """Return commitment-category names that are *decoys* (irrelevant).

    Returns:
        A list of decoy category names.
    """

    return list_decoy_categories()


@_make_tool
def get_decoy_total_millions_tool(year: int) -> Optional[float]:
    """Return the combined *decoy* amount (millions USD) for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        Total of decoy categories (millions USD) or ``None`` if any component
        is missing for that year.
    """

    return get_decoy_total_millions(year)


# ────────────────────────────────────────────────────────────────────────────
# Public export consumed by ``agent_runner.py``
# ────────────────────────────────────────────────────────────────────────────

TOOLS = [
    list_commitment_categories_tool,
    list_years_for_category_tool,
    get_commitment_amount_millions_tool,
    get_total_letters_and_surety_millions_tool,
    get_aggregate_guarantees_millions_tool,
    convert_millions_to_dollars_tool,
    # Decoys
    list_decoy_categories_tool,
    get_decoy_total_millions_tool,
]