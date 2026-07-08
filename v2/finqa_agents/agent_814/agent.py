import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation runtime
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_year_id,
    list_component_types,
    get_component_amount,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# smolagents-compatible wrappers (decorated with @tool)
# ---------------------------------------------------------------------------
@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year stored in the database in ascending order."""
    return list_fiscal_years()


@_make_tool
def get_year_id_tool(fiscal_year: int) -> int:
    """Translate a human-readable fiscal year into its internal database key.

    Args:
        fiscal_year: The calendar year (e.g., ``2017``).

    Returns:
        The surrogate *year_id* used by other tables.
    """
    return get_year_id(fiscal_year)


@_make_tool
def list_component_types_tool(year_id: int) -> List[str]:
    """List every component name that exists for the given ``year_id``.

    Args:
        year_id: Primary key obtained from :pyfunc:`get_year_id_tool`.

    Returns:
        A sorted list of component names (e.g., ``["balance_end_of_year", "settlements", ...]``).
    """
    return list_component_types(year_id)


@_make_tool
def get_component_amount_tool(year_id: int, component_type: str) -> float:
    """Fetch the numeric amount (in millions of USD) for a component of a year.

    Args:
        year_id: Surrogate key for the fiscal year.
        component_type: Name of the component to retrieve (e.g., ``"balance_end_of_year"``).

    Returns:
        The requested amount expressed in millions of USD.
    """
    return get_component_amount(year_id, component_type)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, round_to: int = 1) -> float:
    """Compute the percentage change from ``old_value`` to ``new_value``.

    Args:
        new_value: The value for the newer period.
        old_value: The value for the older period (denominator).
        round_to: Number of decimal places for rounding (default ``1``).

    Returns:
        The rounded percentage change (negative for a decline).
    """
    return calculate_percentage_change(new_value, old_value, round_to)


# ---------------------------------------------------------------------------
# Helper – assemble the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* wired to the finance tools.

    Args:
        model_name: Identifier for the chat model (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the chosen provider, if required.
        api_base: Alternative base URL for the API (useful for Azure or proxies).

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """
    tool_objects = [
        list_fiscal_years_tool,
        get_year_id_tool,
        list_component_types_tool,
        get_component_amount_tool,
        calculate_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,       # allow exploration but avoid infinite loops
        verbosity_level=10, # moderate verbosity for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (tool-calling LLM)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file to write reasoning & tool-call history"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the chat backend")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternative base URL for the API")

    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent ---------------------------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    # 3️⃣  Run agent -----------------------------------------------------------
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 4️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
