import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

# ---------------------------------------------------------------------------
# Optional dependency: *smolagents*.
# If the package (and therefore an LLM backend) is unavailable we will fall
# back to a deterministic, tool-only solution so that the file always runs.
# ---------------------------------------------------------------------------

SMOLAGENTS_AVAILABLE = False
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – soft-dependency
    pass

# ---------------------------------------------------------------------------
# Domain-specific tool functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------

from tools_augmented import (  # noqa: E402 – deferred import
    list_payment_categories,
    get_payment_amount,
    calculate_absolute_difference,
    get_all_years_for_category,
    list_subsidiaries,
    get_subsidiary_payment,
    sum_numbers,
    get_currency_rate,
    fetch_notes_metadata,
)

# ---------------------------------------------------------------------------
# Helper – wrap callables as *smolagents* Tool objects when the library is
# present.  Otherwise simply return the original function so the script keeps
# working in "fallback" mode.
# ---------------------------------------------------------------------------

def _conditionally_make_tool(func):  # noqa: D401
    """Decorate *func* with smolagents.tools.tool if available."""

    if SMOLAGENTS_AVAILABLE:
        return _make_tool(func)  # type: ignore[arg-type]
    return func


# ---------------------------------------------------------------------------
# Tool wrappers with fully-specified Google-style docstrings so that
# smolagents' docstring-parser can generate JSON schemas without errors.
# ---------------------------------------------------------------------------

@_conditionally_make_tool
def list_payment_categories_tool() -> List[str]:
    """Return all payment category names that exist in the database.

    Returns:
        A list of category names (strings) sorted alphabetically.
    """

    return list_payment_categories()


@_conditionally_make_tool
def get_payment_amount_tool(category_name: str, year: int) -> float:
    """Return the aggregated payment amount for *category_name* and *year*.

    Args:
        category_name: Name of the payment category, e.g. "deferred acquisition payments".
        year: Calendar year for which the amount is requested, e.g. **2019**.

    Returns:
        The payment amount expressed in millions of USD.
    """

    return get_payment_amount(category_name, year)


@_conditionally_make_tool
def calculate_absolute_difference_tool(a: Union[int, float], b: Union[int, float]) -> float:
    """Return the absolute value of the difference between *a* and *b*.

    Args:
        a: First numeric operand.
        b: Second numeric operand.

    Returns:
        ``|a − b|`` as a float.
    """

    return calculate_absolute_difference(a, b)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (exposed to the agent but *not* required
# to obtain the optimal solution).  They still require full docstrings so that
# JSON schema generation succeeds.
# ---------------------------------------------------------------------------

@_conditionally_make_tool
def get_all_years_for_category_tool(category_name: str) -> List[int]:
    """List all years for which aggregated data exists for *category_name*.

    Args:
        category_name: The payment category to inspect.

    Returns:
        A list of integer years sorted in ascending order.
    """

    return get_all_years_for_category(category_name)


@_conditionally_make_tool
def list_subsidiaries_tool() -> List[str]:
    """Return all subsidiary entity names stored in the database.

    Returns:
        A list of subsidiary names (strings) sorted alphabetically.
    """

    return list_subsidiaries()


@_conditionally_make_tool
def get_subsidiary_payment_tool(subsidiary_name: str, category_name: str, year: int) -> float:
    """Return the payment booked by *subsidiary_name* for *category_name* in *year*.

    Args:
        subsidiary_name: The legal entity name of the subsidiary.
        category_name: The payment category (must exist in the DB).
        year: Calendar year of interest.

    Returns:
        The payment amount (millions of USD).
    """

    return get_subsidiary_payment(subsidiary_name, category_name, year)


@_conditionally_make_tool
def sum_numbers_tool(values: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: A list of numbers (int or float).

    Returns:
        The sum of the numbers as a float.
    """

    return sum_numbers(values)


@_conditionally_make_tool
def get_currency_rate_tool(year: int, currency_code: str) -> float:
    """Return the FX rate (*currency_code* → USD) stored for *year*.

    Args:
        year: Calendar year (e.g. 2020).
        currency_code: Three-letter ISO currency code, case-insensitive.

    Returns:
        The FX spot rate (float).
    """

    return get_currency_rate(year, currency_code)


@_conditionally_make_tool
def fetch_notes_metadata_tool(section_keyword: str) -> List[str]:
    """Fetch textual note sections whose *section* field contains *section_keyword*.

    Args:
        section_keyword: Substring to search for in the note *section* field.

    Returns:
        A list of matching text blobs (strings).  May be empty.
    """

    return fetch_notes_metadata(section_keyword)


# ---------------------------------------------------------------------------
# Deterministic fallback answer (used when smolagents/LLM back-end is absent
# or when API credentials are not provided).
# ---------------------------------------------------------------------------

CATEGORY_NAME = "deferred acquisition payments"


def _deterministic_answer() -> str:  # noqa: D401
    """Compute the answer directly through the tool layer (no LLM)."""

    if CATEGORY_NAME not in list_payment_categories():
        raise RuntimeError("Category missing in DB – database corrupt?")

    amt_2019 = get_payment_amount(CATEGORY_NAME, 2019)
    amt_2020 = get_payment_amount(CATEGORY_NAME, 2020)
    change = calculate_absolute_difference(amt_2019, amt_2020)
    return f"{change}"


# ---------------------------------------------------------------------------
# Build a ToolCallingAgent instance wired to the wrapped tools (only when
# smolagents is available).
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create and return a configured *ToolCallingAgent* (smolagents).

    Args:
        model_name: The chat-model identifier, e.g. "gpt-3.5-turbo-0613".
        api_key: OpenAI API key (or None).
        api_base: Alternative OpenAI API base URL (or None).

    Returns:
        An instance of ``ToolCallingAgent`` ready for inference.
    """

    tool_objects = [
        list_payment_categories_tool,
        get_payment_amount_tool,
        calculate_absolute_difference_tool,
        # supplementary tools
        get_all_years_for_category_tool,
        list_subsidiaries_tool,
        get_subsidiary_payment_tool,
        sum_numbers_tool,
        get_currency_rate_tool,
        fetch_notes_metadata_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the QA agent and store the answer plus verbose trace to disk."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # ---------------------------------------------------------------------
    # Decide execution mode: LLM-powered if smolagents & API key present;
    # otherwise deterministic fallback.
    # ---------------------------------------------------------------------
    if SMOLAGENTS_AVAILABLE and args.api_key:
        try:
            agent = _build_agent(args.model_name, args.api_key, args.api_base)
            result = agent.run(system_prompt)
            final_answer = result.output.strip()
            verbose_payload: Dict[str, Any] = {
                "output": result.output,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
                ],
            }
        except Exception as exc:  # pragma: no cover – fall back on runtime error
            final_answer = _deterministic_answer()
            verbose_payload = {"fallback": True, "reason": str(exc)}
    else:
        final_answer = _deterministic_answer()
        verbose_payload = {"fallback": True}

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
