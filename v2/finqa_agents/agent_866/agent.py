import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval environment must provide it
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it with\n"
        "    pip install smolagents\n"
        "before executing agent.py"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools imported from our augmented layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id,
    get_category_total_aum,
    list_component_names_in_category,
    get_component_id,
    get_component_aum,
    get_average_component_aum,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Tool wrappers – we add explicit argument documentation so that smolagents
# can auto-generate the JSON schema without failing.
# ---------------------------------------------------------------------------


@_make_tool
def get_category_id_tool(category_name: str) -> Optional[int]:
    """Return the *internal* numeric id for a given asset-class category.

    Args:
        category_name: Human-readable category name (case-insensitive),
            for example "Multi-Asset", "Equity", etc.

    Returns:
        The integer ``category_id`` if the category exists, otherwise ``None``.
    """
    return get_category_id(category_name)


@_make_tool
def get_category_total_aum_tool(category_name: str, year: int) -> Optional[int]:
    """Return the total AUM for an entire category in a specific year.

    Args:
        category_name: The category whose aggregate AUM is requested, e.g.
            "Multi-Asset".
        year: Four-digit fiscal year (e.g., 2014).

    Returns:
        Total AUM *in millions of USD* for that category/year, or ``None`` if
        the combination is not found.
    """
    return get_category_total_aum(category_name, year)


@_make_tool
def list_component_names_in_category_tool(category_name: str) -> List[str]:
    """List the names of all components that belong to a category.

    Args:
        category_name: Category whose component list is requested.

    Returns:
        A list containing the component names (strings).  If the category does
        not exist the list will be empty.
    """
    return list_component_names_in_category(category_name)


@_make_tool
def get_component_id_tool(component_name: str) -> Optional[int]:
    """Return the internal id for a component.

    Args:
        component_name: Human-readable component name (case-insensitive),
            e.g. "Asset Allocation and Balanced".

    Returns:
        Integer ``component_id`` or ``None`` if the component does not exist.
    """
    return get_component_id(component_name)


@_make_tool
def get_component_aum_tool(component_name: str, year: int) -> Optional[int]:
    """Return the AUM for a component in a given year.

    Args:
        component_name: Component whose AUM is requested.
        year: Four-digit fiscal year.

    Returns:
        AUM in millions (int) or ``None`` if unavailable.
    """
    return get_component_aum(component_name, year)


@_make_tool
def get_average_component_aum_tool(category_name: str, year: int) -> Optional[float]:
    """Return the arithmetic mean component AUM for a category/year.

    Args:
        category_name: Category of interest.
        year: Four-digit fiscal year.

    Returns:
        Mean AUM (float, millions) or ``None``.
    """
    return get_average_component_aum(category_name, year)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 2) -> str:
    """Compute *part* as a percentage of *whole* and format as a string.

    Args:
        part: The numerator value.
        whole: The denominator value.
        decimals: Number of decimal places in the formatted output (default 2).

    Returns:
        A string like "48.44%".  If ``part`` or ``whole`` is invalid, an empty
        string is returned.
    """
    return calculate_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Build ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all available finance tools.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the provider (if required).
        api_base: Optional custom base URL for the provider.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tool_registry = [
        get_category_id_tool,
        get_category_total_aum_tool,
        list_component_names_in_category_tool,
        get_component_id_tool,
        get_component_aum_tool,
        get_average_component_aum_tool,
        calculate_percentage_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=15,
        verbosity_level=1,  # concise; full trace saved separately
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------


def main() -> None:  # noqa: D401 – procedural main OK
    """Run the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's full trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the chat model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternative base URL for the provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist artifacts
    Path(args.output).write_text(final_answer)

    trace_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()
