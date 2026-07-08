import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict

# ---------------------------------------------------------------------------
# smolagents imports – these MUST be available in the evaluation runtime.   
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required for `agent.py` to work. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolset.                
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    get_entity_id,
    list_all_dates,
    get_date_id,
    get_cumulative_return_by_ids,
    get_cumulative_return,
    subtract,
    format_as_percentage,
    get_index_metadata,
    list_entities_by_region,
)

###############################################################################
# 1️⃣  Wrap every underlying Python helper with the smolagents `@tool` decorator
#     Each wrapper **MUST** have a fully-fledged docstring that includes an     
#     "Args:" section for every parameter so that smolagents can generate a    
#     JSON schema without errors.                                              
###############################################################################

@_tool
def list_all_entities_tool() -> List[str]:  # type: ignore[valid-type]
    """Return every entity name available in the dataset.

    Returns:
        List[str]: Alphabetically-sorted entity names (e.g., "cadence design systems inc.").
    """
    return list_all_entities()


@_tool
def get_entity_id_tool(entity_name: str) -> int:  # type: ignore[valid-type]
    """Translate a textual entity name to its numeric identifier.

    Args:
        entity_name (str): Exact entity name as returned by ``list_all_entities_tool``.

    Returns:
        int: Internal numeric identifier for the entity.
    """
    return get_entity_id(entity_name)


@_tool
def list_all_dates_tool() -> List[str]:  # type: ignore[valid-type]
    """Return every date string stored in the dataset.

    Returns:
        List[str]: Chronologically-sorted date strings (e.g., "12/29/07").
    """
    return list_all_dates()


@_tool
def get_date_id_tool(date_str: str) -> int:  # type: ignore[valid-type]
    """Translate a date string to its numeric identifier.

    Args:
        date_str (str): Date in the same textual format returned by ``list_all_dates_tool``.

    Returns:
        int: Internal numeric identifier for the date.
    """
    return get_date_id(date_str)


@_tool
def get_cumulative_return_by_ids_tool(entity_id: int, date_id: int) -> float:  # type: ignore[valid-type]
    """Fetch the cumulative return index value using numeric identifiers.

    Args:
        entity_id (int): Numeric identifier obtained via ``get_entity_id_tool``.
        date_id (int): Numeric identifier obtained via ``get_date_id_tool``.

    Returns:
        float: Cumulative total shareholder-return index value.
    """
    return get_cumulative_return_by_ids(entity_id, date_id)


@_tool
def get_cumulative_return_tool(entity_name: str, date_str: str) -> float:  # type: ignore[valid-type]
    """Convenience wrapper that fetches the cumulative return in one call.

    Args:
        entity_name (str): Exact entity name.
        date_str (str): Date string (e.g., "12/29/07").

    Returns:
        float: Cumulative total shareholder-return index value.
    """
    return get_cumulative_return(entity_name, date_str)


@_tool
def subtract_tool(value_a: float, value_b: float) -> float:  # type: ignore[valid-type]
    """Return *value_a minus value_b*.

    Args:
        value_a (float): First value.
        value_b (float): Second value to subtract from the first.

    Returns:
        float: ``value_a - value_b``.
    """
    return subtract(value_a, value_b)


@_tool
def format_as_percentage_tool(value: float, decimals: int = 2) -> str:  # type: ignore[valid-type]
    """Format a numeric value as a percentage string.

    Args:
        value (float): Value to format.
        decimals (int, optional): Number of decimal places. Defaults to 2.

    Returns:
        str: Formatted percentage string (e.g., "-43.05%").
    """
    return format_as_percentage(value, decimals)


# Distractor helpers – still exposed to keep the toolbox realistic ------------

@_tool
def get_index_metadata_tool(entity_name: str) -> Dict[str, str]:  # type: ignore[valid-type]
    """Retrieve miscellaneous descriptive metadata for an entity.

    Args:
        entity_name (str): Exact entity name.

    Returns:
        Dict[str, str]: Metadata such as inception year, region, sector focus.
    """
    return get_index_metadata(entity_name)


@_tool
def list_entities_by_region_tool(region: str) -> List[str]:  # type: ignore[valid-type]
    """List entities that belong to a specified geographical region.

    Args:
        region (str): Region name as stored in metadata (e.g., "North America").

    Returns:
        List[str]: Entity names operating in the specified region.
    """
    return list_entities_by_region(region)

###############################################################################
# 2️⃣  Helper – build a ToolCallingAgent instance wired to these tools        #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` equipped with all public wrappers.

    Args:
        model_name (str): Name / ID of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider (if needed).
        api_base (Optional[str]): Alternative base URL for the model endpoint.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tool_objects = [
        list_all_entities_tool,
        get_entity_id_tool,
        list_all_dates_tool,
        get_date_id_tool,
        get_cumulative_return_by_ids_tool,
        get_cumulative_return_tool,
        subtract_tool,
        format_as_percentage_tool,
        get_index_metadata_tool,
        list_entities_by_region_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,  # concise stdout; full trace saved separately
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name / ID")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL, if any")
    args = parser.parse_args()

    # 1. Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2. Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()
    verbose_payload: Dict[str, object] = {
        "output": agent_result.output,
        "messages": [str(m) for m in getattr(agent_result, "messages", [])],
    }

    # 3. Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
