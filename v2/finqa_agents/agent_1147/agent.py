import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id_by_name,
    get_metric_value,
    list_available_years_for_category,
    list_all_category_names,
    compute_percentage,
)

###############################################################################
#  Tool wrappers – each docstring **must** describe every argument so that   #
#  smolagents can generate a JSON schema without errors.                     #
###############################################################################


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> Optional[int]:
    """Retrieve the internal numeric identifier of an ownership category.

    Args:
        category_name: The human-readable name of the ownership category (for
            example, "unconsolidated", "consolidated", or "total").  The look-
            up is case-insensitive.

    Returns:
        The *category_id* as stored in the database, or **None** if the name is
        not present.
    """
    return get_category_id_by_name(category_name)


@_make_tool
def get_metric_value_tool(category_id: int, metric: str, year: int) -> Optional[int]:
    """Fetch a numeric *metric* for a given (category, year) tuple.

    Args:
        category_id: The internal identifier obtained from
            `get_category_id_by_name_tool`.
        metric: The metric to retrieve (e.g. ``"units"`` or ``"communities"``).
        year: The fiscal year of interest (e.g. ``2018``).

    Returns:
        The integer value of the requested metric, or **None** if the tuple is
        absent from the database.
    """
    return get_metric_value(category_id, metric, year)


@_make_tool
def list_available_years_for_category_tool(category_name: str) -> List[int]:
    """List all reporting years for which *any* metric exists.

    Args:
        category_name: Human-readable ownership category name (case-insensitive).

    Returns:
        A sorted list of integer years for which the database contains at least
        one metric for the specified category.  An empty list indicates that no
        data are available.
    """
    return list_available_years_for_category(category_name)


@_make_tool
def list_all_category_names_tool() -> List[str]:
    """Return every ownership category name recorded in the database.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_all_category_names()


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Convert *numerator / denominator* into a formatted percentage string.

    Args:
        numerator: The numerator of the fraction.
        denominator: The denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to include in the result.  Defaults
            to ``2``.

    Returns:
        A string such as ``"12.34%"`` representing the percentage.
    """
    return compute_percentage(numerator, denominator, decimals)

###############################################################################
#  Helper to assemble and execute the agent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to our set of tools.

    Args:
        model_name: Identifier of the OpenAI chat model to use.
        api_key: OpenAI API key (falls back to env var if *None*).
        api_base: Optional base URL override for the OpenAI endpoint.

    Returns:
        An instance of ``ToolCallingAgent`` ready to `.run()` with a system
        prompt.
    """

    tool_objects = [
        get_category_id_by_name_tool,
        get_metric_value_tool,
        list_available_years_for_category_tool,
        list_all_category_names_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # generous budget
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
#  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist both the answer and the verbose trace."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key – falls back to env var if omitted")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # 4️⃣  Persist verbose trace for debugging
    trace = {
        "answer": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()