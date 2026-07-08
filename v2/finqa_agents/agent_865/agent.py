import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (light-weight agent-orchestration library)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    get_entity_type,
    get_latest_date,
    get_latest_trading_date_for_year,
    get_cumulative_return,
    get_latest_cumulative_return,
    subtract,
    to_percentage_string,
)

# ---------------------------------------------------------------------------
#  Tool wrappers – each helper is exposed to the LLM via the @_tool decorator
#  NOTE: smolagents requires *fully-documented* Google-style or NumPy-style
#  docstrings so it can build a JSON schema for the function signature.
# ---------------------------------------------------------------------------


@_tool
def list_all_entities_tool(entity_type: Optional[str] = None) -> List[str]:
    """Return every entity name in the database.

    Args:
        entity_type: Optional filter – pass "company" or "index" to return
            only entities of that type.  If *None*, no filtering is applied.

    Returns:
        A list of entity names sorted alphabetically.
    """

    return list_all_entities(entity_type)


@_tool
def get_entity_type_tool(entity_name: str) -> str:
    """Return the type of the supplied entity.

    Args:
        entity_name: The exact name of the entity (case sensitive).

    Returns:
        Either the string "company" or "index".
    """

    return get_entity_type(entity_name)


@_tool
def get_latest_date_tool() -> str:
    """Return the most recent calendar date stored in the database.

    Returns:
        ISO-formatted date string (YYYY-MM-DD) corresponding to the most recent
        entry in the *dates* table.
    """

    return get_latest_date()


@_tool
def get_latest_trading_date_for_year_tool(year: int) -> str:
    """Return the last trading day in a given calendar year.

    Args:
        year: Four-digit calendar year (e.g. 2015).

    Returns:
        ISO-formatted date string for the final trading day of *year*.
    """

    return get_latest_trading_date_for_year(year)


@_tool
def get_cumulative_return_tool(entity_name: str, iso_date: str) -> float:
    """Fetch the cumulative-return index value for *entity_name* on *iso_date*.

    Args:
        entity_name: Exact entity name (e.g. "American Airlines Group Inc.").
        iso_date:   Date of interest in ISO format (YYYY-MM-DD).

    Returns:
        Cumulative return index value as a float.
    """

    return get_cumulative_return(entity_name, iso_date)


@_tool
def get_latest_cumulative_return_tool(entity_name: str) -> dict:
    """Return the most recent cumulative-return observation for an entity.

    Args:
        entity_name: Exact entity name.

    Returns:
        A dictionary with keys:
            date  – ISO date string of the latest observation.
            value – Cumulative return index value (float) for that date.
    """

    return get_latest_cumulative_return(entity_name)


@_tool
def subtract_tool(a: float, b: float) -> float:
    """Subtract *b* from *a*.

    Args:
        a: Minuend.
        b: Subtrahend.

    Returns:
        The arithmetic result *a − b*.
    """

    return subtract(a, b)


@_tool
def to_percentage_string_tool(value: float) -> str:
    """Convert a numeric value to a whole-number percentage string.

    Args:
        value: Numeric value, typically the result of a subtraction between two
            cumulative-return index values.

    Returns:
        Percentage string with a trailing percent sign (e.g. "48%").
    """

    return to_percentage_string(value)


TOOLS = [
    list_all_entities_tool,
    get_entity_type_tool,
    get_latest_date_tool,
    get_latest_trading_date_for_year_tool,
    get_cumulative_return_tool,
    get_latest_cumulative_return_tool,
    subtract_tool,
    to_percentage_string_tool,
]

# ---------------------------------------------------------------------------
# Helper to build a fully-wired ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 10,
) -> ToolCallingAgent:
    """Factory that returns a ToolCallingAgent pre-wired to our tools.

    Args:
        model_name: Underlying chat model identifier (defaults to OpenAI gpt-3.5-turbo-0613).
        api_key:    API key for the selected provider (if required).
        api_base:   Optional custom API endpoint.
        max_steps:  Safety cap on the number of reasoning/tool-calling steps.

    Returns:
        A configured ToolCallingAgent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=max_steps,
        verbosity_level=2,  # capture intermediate reasoning for debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and save both the plain answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the finance QA tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool invocation trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent and run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
