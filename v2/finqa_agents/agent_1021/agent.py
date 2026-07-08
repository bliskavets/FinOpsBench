import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – `smolagents`
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation infra must provide it
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from *our* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_employee_categories,
    list_divisions,
    get_headcount,
    get_headcounts_for_category,
    is_category_included,
    get_division_total,
    list_aircraft_types,
    get_units_for_aircraft,
)

###############################################################################
# 1.  Wrap raw Python functions as SmolAgents tools                          #
###############################################################################

@_make_tool
def list_employee_categories_tool(include_noise: bool = False) -> List[str]:
    """Return employee category names.

    Args:
        include_noise: If *True* the result also contains categories **not**
            included in the official employee totals (e.g. interns,
            contractors).  Default is *False* so that only official categories
            are returned.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_employee_categories(include_noise)


@_make_tool
def list_divisions_tool() -> List[str]:
    """Return the airline’s operating divisions.

    Returns:
        A list of division names (e.g. “mainline operations”).
    """
    return list_divisions()


@_make_tool
def get_headcount_tool(category: str, division: str) -> int:
    """Head-count for *category* within *division*.

    Args:
        category: Job category, e.g. "passenger service personnel".
        division: Operating division, e.g. "mainline operations".

    Returns:
        Number of employees (integer).
    """
    return get_headcount(category, division)


@_make_tool
def get_headcounts_for_category_tool(category: str) -> List[Tuple[str, int]]:
    """Return head-counts across all divisions for a category.

    Args:
        category: Job category to query.

    Returns:
        A list of ``(division, headcount)`` tuples ordered by division name.
    """
    return get_headcounts_for_category(category)


@_make_tool
def is_category_included_tool(category: str) -> bool:
    """Whether *category* is part of the official employee totals.

    Args:
        category: Job category to check.

    Returns:
        ``True`` if the category is included in totals, else ``False``.
    """
    return is_category_included(category)


@_make_tool
def get_division_total_tool(division: str, include_noise: bool = False) -> int:
    """Total employees in an operating division.

    Args:
        division: Division name.
        include_noise: If *True*, noise categories (interns, contractors, …)
            are included in the sum.  Defaults to *False*.

    Returns:
        Total employee count for the division.
    """
    return get_division_total(division, include_noise)

# ---------------------------  Distractor tools  --------------------------- #

@_make_tool
def list_aircraft_types_tool() -> List[str]:
    """Return aircraft types in the fleet (distractor).

    Returns:
        List of aircraft type names.
    """
    return list_aircraft_types()


@_make_tool
def get_units_for_aircraft_tool(aircraft_type: str) -> int:
    """Units of a specific aircraft type (distractor).

    Args:
        aircraft_type: Aircraft type, e.g. "Boeing 737".

    Returns:
        Number of aircraft of the requested type.
    """
    return get_units_for_aircraft(aircraft_type)

###############################################################################
# 2.  Agent factory                                                          #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to our tools.

    Args:
        model_name: Chat model identifier compatible with OpenAI API.
        api_key:    OpenAI API key (if required by the execution environment).
        api_base:   Custom base URL (for Azure / self-hosted endpoints).

    Returns:
        Configured ``ToolCallingAgent`` instance ready to run.
    """

    tool_inventory = [
        list_employee_categories_tool,
        list_divisions_tool,
        get_headcount_tool,
        get_headcounts_for_category_tool,
        is_category_included_tool,
        get_division_total_tool,
        # Distractors ↓
        list_aircraft_types_tool,
        get_units_for_aircraft_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_inventory,
        model=model,
        max_steps=12,  # Optimal solution needs ~4; allow some slack
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# 3.  CLI entry-point                                                        #
###############################################################################

def main() -> None:
    """Run the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the airline-employment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID (OpenAI API)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
