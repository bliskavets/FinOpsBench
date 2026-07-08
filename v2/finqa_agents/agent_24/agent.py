import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents provided in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers – imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_category_identifier,
    get_metric_value,
    calculate_percentage,
    list_all_categories,
    get_region_communities,
    get_units_for_category,
)

# ---------------------------------------------------------------------------
# smolagents tool wrappers (each *must* have full Google-style docstrings)
# ---------------------------------------------------------------------------


@_make_tool
def resolve_category_identifier_tool(name_or_alias: str) -> int:
    """Return the internal identifier for a (possibly aliased) category.

    Args:
        name_or_alias: Text label such as "consolidated", "TOTAL", or an alias.

    Returns:
        The integer *id* for the category, or ``0`` if the label cannot be
        resolved.
    """
    cid = resolve_category_identifier(name_or_alias)
    return cid if cid is not None else 0


@_make_tool
def get_metric_value_tool(category_identifier: str, metric_name: str) -> int:
    """Fetch a numeric *metric* (e.g. communities, units) for a category.

    Args:
        category_identifier: Either a canonical/alias text label **or** an
            already-resolved numeric identifier for the category.
        metric_name: Name of the metric to retrieve (e.g. "communities", "units").

    Returns:
        The integer value of the requested metric, or ``0`` if not found.
    """
    return get_metric_value(category_identifier, metric_name)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, precision: int = 2) -> str:
    """Format ``part / whole`` as a percentage string.

    Args:
        part: Numerator in the percentage calculation.
        whole: Denominator in the percentage calculation.
        precision: Number of decimal places to include (default: 2).

    Returns:
        Percentage string like "55.12%".
    """
    return calculate_percentage(part, whole, precision)


@_make_tool
def list_all_categories_tool() -> List[str]:
    """List every canonical category name present in the database.

    Returns:
        A list of category names (strings).
    """
    return list_all_categories()


@_make_tool
def get_region_communities_tool(region: str, category: str) -> int:
    """Return how many communities of *category* exist in *region*.

    Args:
        region: Geographic region (e.g. "South").
        category: Category label (e.g. "consolidated").

    Returns:
        Integer count of communities matching the criteria, or ``0`` if none.
    """
    return get_region_communities(region, category)


@_make_tool
def get_units_for_category_tool(category: str) -> int:
    """Return the number of *units* for the given category.

    Args:
        category: Category label (e.g. "consolidated").

    Returns:
        Integer count of units for the category, or ``0`` if not found.
    """
    return get_units_for_category(category)


# ---------------------------------------------------------------------------
# Utility to build a ToolCallingAgent wired to our wrappers
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return the *smolagents* ToolCallingAgent.

    Args:
        model_name: Model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key: Provider API key.
        api_base: Optional custom base URL for the API provider.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """
    tools = [
        resolve_category_identifier_tool,
        get_metric_value_tool,
        calculate_percentage_tool,
        list_all_categories_tool,
        get_region_communities_tool,
        get_units_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep stdout clean; reasoning stored separately
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with a system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-environment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # convert Message objects (if any) via model_dump for JSON serialisation
    messages_serialised: List[Dict[str, Any]] = []
    for m in result.messages:
        if hasattr(m, "model_dump"):
            messages_serialised.append(m.model_dump())
        else:
            messages_serialised.append(str(m))

    Path(args.output_verbose).write_text(json.dumps({
        "output": final_answer,
        "messages": messages_serialised,
    }, indent=2))


if __name__ == "__main__":
    main()
