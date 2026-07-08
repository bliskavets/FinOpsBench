"""agent.py – Corrected version.

Runs a smolagents `ToolCallingAgent` on the synthetic finance environment that
answers the TDR-specific-reserves question.

Fixes relative to the previous (crashing) version:
* Every function decorated with `@tool` must have a Google-style docstring that
  contains *per-argument* descriptions.  The smolagents helper
  `get_json_schema` parses those docstrings and raises an exception when any
  argument is undocumented.  All wrappers now fully document their parameters.
* Removed the accidental second half of the file that contained an unrelated
  LIBOR / FX tool-set (it belonged to a different exercise).  Only the tools
  relevant to the current finance database remain, preventing namespace
  pollution and avoiding confusion for the LLM.

CLI arguments (unchanged):
    --system_prompt_file  Path to the system-prompt text file
    --model_name          LLM model identifier (default: gpt-3.5-turbo-0613)
    --api_key             API key for the provider (passed straight to smolagents)
    --api_base            Optional alternate API base URL
    --output              Path where ONLY the agent’s final answer will be written
    --output_verbose      Path where a JSON dump of the full agent result –
                          including tool-call trace – will be written.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# smolagents imports – will throw at runtime if package missing, as intended
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra installs deps
    raise ImportError(
        "The 'smolagents' package is required to run agent.py.\n"
        "Install it via  pip install smolagents  before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (import tool functions implemented in tools_augmented)
# ---------------------------------------------------------------------------
import tools_augmented as t  # alias for brevity

###############################################################################
# Helper – wrap each function we want the LLM to call
###############################################################################

@_make_tool
def get_year_id_tool(calendar_year: int) -> int:
    """Return the internal *year_id* corresponding to a calendar year.

    Args:
        calendar_year: Four-digit calendar year such as ``2014``.

    Returns:
        The integer ``year_id`` used as primary key in the ``dim_year`` table.
    """
    return t.get_year_id(calendar_year)


@_make_tool
def get_reserve_type_id_tool(category: str) -> int:
    """Return the internal identifier for a reserve *category*.

    Args:
        category: Reserve category name, for example ``"specific"`` or
            ``"general"``.  Case-insensitive.

    Returns:
        Integer ``reserve_type_id`` from the ``dim_reserve_type`` table.
    """
    return t.get_reserve_type_id(category)


@_make_tool
def get_reserve_amount_million_tool(year_id: int, reserve_type_id: int) -> float:
    """Fetch reserve amount (in millions of USD).

    Args:
        year_id: Primary-key identifier for the year (from ``dim_year``).
        reserve_type_id: Primary-key identifier for the reserve category
            (from ``dim_reserve_type``).

    Returns:
        Reserve amount expressed in *millions* of U.S. dollars.
    """
    return t.get_reserve_amount_million(year_id, reserve_type_id)


@_make_tool
def million_to_billion_tool(amount_million: float) -> float:
    """Convert an amount stated in millions of USD to billions.

    Args:
        amount_million: Numeric amount in millions.

    Returns:
        Equivalent amount in billions (float).
    """
    return t.million_to_billion(amount_million)


@_make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Return the arithmetic sum ``a + b``.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        The sum as ``float``.
    """
    return t.add_numbers(a, b)


@_make_tool
def format_billion_number_tool(number: float) -> str:
    """Format a *billions* number so sub-unitary values drop the leading zero.

    Args:
        number: Numeric value expressed in billions.

    Returns:
        Formatted string, e.g., ``".9"`` instead of ``"0.9"``.
    """
    return t.format_billion_number(number)

# ---------------------------------------------------------------------------
# Optional / noise tools to increase environment complexity (unchanged)
# ---------------------------------------------------------------------------

@_make_tool
def list_all_years_tool() -> list[int]:
    """Return all calendar years present in the database (noise tool).

    Returns:
        List of integer years ordered ascending.
    """
    return t.list_all_years()


@_make_tool
def list_reserve_categories_tool() -> list[str]:
    """Return the set of reserve categories available (noise tool).

    Returns:
        List of category strings, e.g., ``["economic", "general", "specific"]``.
    """
    return t.list_reserve_categories()


@_make_tool
def get_general_reserve_amount_billion_tool(calendar_year: int) -> float:
    """Return *general* reserve amount for a given year (distractor).

    Args:
        calendar_year: Four-digit calendar year.

    Returns:
        General reserve amount expressed in billions of USD.
    """
    return t.get_general_reserve_amount_billion(calendar_year)


@_make_tool
def list_unit_conversion_factors_tool() -> list[tuple[str, float]]:
    """Return unit-conversion factors stored in the DB (noise tool).

    Returns:
        List of ``(unit, factor_to_billion)`` tuples.
    """
    return t.list_unit_conversion_factors()

###############################################################################
# Helper – construct the agent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired to all declared tools.

    Args:
        model_name: Identifier of the chat model (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: Provider API key or ``None`` if the environment variable is used.
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        Configured ``ToolCallingAgent`` ready to `run()`.
    """
    tool_objects = [
        # Core tools
        get_year_id_tool,
        get_reserve_type_id_tool,
        get_reserve_amount_million_tool,
        million_to_billion_tool,
        add_numbers_tool,
        format_billion_number_tool,
        # Noise tools
        list_all_years_tool,
        list_reserve_categories_tool,
        get_general_reserve_amount_billion_tool,
        list_unit_conversion_factors_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous upper bound
        return_full_result=True,
        verbosity_level=20,    # capture reasoning for the verbose log
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative entry-point
    """Parse CLI args, run the agent, and persist both short & verbose outputs."""
    parser = argparse.ArgumentParser(description="Run the finance QA tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True, help="File to write ONLY the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File to write a JSON object containing the agent's full reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    #    a) Short answer
    Path(args.output).write_text(str(result.output).strip(), encoding="utf-8")

    #    b) Verbose JSON – leverage pydantic's model_dump when available
    try:
        verbose_payload = result.model_dump()  # type: ignore[attr-defined]
    except AttributeError:
        # Build an ad-hoc serialisable dict
        verbose_payload = {
            "output": result.output,
            "messages": getattr(result, "messages", None),
            "tool_calls": getattr(result, "tool_calls", None),
        }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
