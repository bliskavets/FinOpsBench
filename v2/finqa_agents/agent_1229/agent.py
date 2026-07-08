import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# External dependency – smol-agents tool wrapper
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id,
    list_core_categories,
    get_track_miles,
    get_route_miles,
    get_distractor_categories,
    sum_miles_for_categories,
    compute_percentage,
    get_headquarters_employee_count,
    get_field_employee_count,
)

###############################################################################
# Wrap low-level helpers into *smol-agents* Tool objects – every tool **must**
# have a fully-qualified docstring that documents *all* parameters so that the
# library can build a JSON schema from it.  Lack of an "Args:" block will lead
# to DocstringParsingException → exactly the error we fix here.
###############################################################################


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the numeric **id** that corresponds to *category_name*.

    Args:
        category_name: Human-readable category name (e.g. "route").

    Returns:
        Integer primary-key of the category inside the database.
    """
    return get_category_id(category_name)


@_make_tool
def list_core_categories_tool() -> List[str]:
    """List the four *core* track-mile categories that sum to *total track miles*.

    Returns:
        A list of category names ordered by id.
    """
    return list_core_categories()


@_make_tool
def get_track_miles_tool(year: int, category_id: int) -> int:
    """Return the mileage figure for a specific *(year, category)* combination.

    Args:
        year: Fiscal year (e.g. 2013).
        category_id: Numeric id of the category (see ``get_category_id_tool``).

    Returns:
        Miles reported for the supplied key.
    """
    return get_track_miles(year, category_id)


@_make_tool
def get_route_miles_tool(year: int) -> int:
    """Shortcut that fetches **route miles** for *year*.

    Args:
        year: Fiscal year.
    Returns:
        Route-mile figure for the year.
    """
    return get_route_miles(year)


@_make_tool
def get_distractor_categories_tool() -> List[str]:
    """Return category names *outside* the core set (distractors).

    Returns:
        List of non-core category names.
    """
    return get_distractor_categories()


@_make_tool
def sum_miles_for_categories_tool(year: int, category_ids: List[int]) -> int:
    """Aggregate miles across several categories for a given *year*.

    Args:
        year: Fiscal year.
        category_ids: List of numeric category ids whose miles should be added.

    Returns:
        Sum of miles for the specified categories in the given year.
    """
    return sum_miles_for_categories(year, category_ids)


@_make_tool
def compute_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:
    """Return ``part / whole`` expressed as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.
        decimals: Number of decimal places in the resulting string (default 1).

    Returns:
        Percentage formatted as a string, e.g. "62.6%".
    """
    return compute_percentage(part, whole, decimals)


# -------------- Distraction / noise tools (not needed for final answer) ----


@_make_tool
def get_headquarters_employee_count_tool(year: int) -> int:
    """Return the number of HQ employees for *year* (irrelevant).

    Args:
        year: Fiscal year.
    Returns:
        Employee head-count at headquarters.
    """
    return get_headquarters_employee_count(year)


@_make_tool
def get_field_employee_count_tool(year: int) -> int:
    """Return the number of *field* employees for *year* (irrelevant).

    Args:
        year: Fiscal year.
    Returns:
        Field employee count.
    """
    return get_field_employee_count(year)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all domain tools.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key:  OpenAI API key.
        api_base: Optional custom base URL for the API.

    Returns:
        Configured ToolCallingAgent instance.
    """

    toolset = [
        get_category_id_tool,
        list_core_categories_tool,
        get_track_miles_tool,
        get_route_miles_tool,
        get_distractor_categories_tool,
        sum_miles_for_categories_tool,
        compute_percentage_tool,
        get_headquarters_employee_count_tool,
        get_field_employee_count_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture reasoning chain
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the given system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the railroad-mileage QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to store the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that captures the full agent result incl. tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the OpenAI API")
    args = parser.parse_args()

    # 1️⃣  Read the prompt that sets the task & tool descriptions
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build the agent & obtain an answer
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer and verbose trace
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": str(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()