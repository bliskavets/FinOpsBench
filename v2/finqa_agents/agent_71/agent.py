import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

###############################################################################
# 3rd-party imports – available in the evaluation environment                 #
###############################################################################
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

###############################################################################
# Domain-specific helper functions (augmented tool-set)                       #
###############################################################################
from tools_augmented import (
    list_acquisitions,
    get_acquisition_segment,
    get_purchase_price,
    get_intangible_category_names,
    get_allocation_for_acquisition_category,
    sum_allocations_for_categories,
    get_total_tangible_allocations,
)

###############################################################################
# ───  Tool wrappers (docstrings include explicit *Args* / *Returns*)  ───    #
###############################################################################


@_tool
def list_acquisitions_tool() -> List[str]:
    """Return the names of every acquisition stored in the database.

    Returns:
        List[str]: Alphabetically-sorted list with acquisition names.
    """

    return list_acquisitions()


@_tool
def get_acquisition_segment_tool(acquisition_name: str) -> str:
    """Return the reporting segment that contains the acquisition.

    Args:
        acquisition_name (str): Exact name of the acquisition (e.g. ``"Star Pizza"``).

    Returns:
        str: Segment label (e.g. ``"Corrugated Packaging"``).
    """

    return get_acquisition_segment(acquisition_name)


@_tool
def get_purchase_price_tool(acquisition_name: str) -> float:
    """Return the *total* purchase price for an acquisition.

    Args:
        acquisition_name (str): Exact name of the acquisition.

    Returns:
        float: Purchase price in **millions of U.S. dollars**.
    """

    return get_purchase_price(acquisition_name)


@_tool
def get_intangible_category_names_tool() -> List[str]:
    """Return the list of allocation categories flagged as intangible.

    Returns:
        List[str]: Category names such as ``"goodwill"``.
    """

    return get_intangible_category_names()


@_tool
def get_allocation_for_acquisition_category_tool(acquisition_name: str, category_name: str) -> float:
    """Return the amount allocated to a category for a given acquisition.

    Args:
        acquisition_name (str): Name of the acquisition.
        category_name (str): Allocation-category label (e.g. ``"goodwill"``).

    Returns:
        float: Allocation amount (millions of U.S. dollars).  Returns ``0.0`` if
            no allocation exists for that category/acquisition.
    """

    return get_allocation_for_acquisition_category(acquisition_name, category_name)


@_tool
def sum_allocations_for_categories_tool(acquisition_name: str, category_names: List[str]) -> float:
    """Return the combined allocation for several categories.

    Args:
        acquisition_name (str): Target acquisition.
        category_names (List[str]): List of allocation-category names whose
            amounts will be aggregated.

    Returns:
        float: Total allocation (millions of U.S. dollars).
    """

    return sum_allocations_for_categories(acquisition_name, category_names)


@_tool
def get_total_tangible_allocations_tool(acquisition_name: str) -> float:
    """Return the aggregate allocation that is *not* intangible (i.e. tangible).

    Args:
        acquisition_name (str): Target acquisition.

    Returns:
        float: Total tangible allocation (millions of U.S. dollars).
    """

    return get_total_tangible_allocations(acquisition_name)

###############################################################################
# Helper – build the ToolCallingAgent                                        #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ``ToolCallingAgent`` wired to tools.

    Args:
        model_name (str): Chat-model ID (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional custom URL for the API endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready for execution.
    """

    tool_registry = [
        list_acquisitions_tool,
        get_acquisition_segment_tool,
        get_purchase_price_tool,
        get_intangible_category_names_tool,
        get_allocation_for_acquisition_category_tool,
        sum_allocations_for_categories_tool,
        get_total_tangible_allocations_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=20,  # emit reasoning chain for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
# Utility – JSON-serialisable copy of ChatMessage objects                     #
###############################################################################

def _serialisable_messages(messages: List[Any]) -> List[Dict[str, Any]]:
    """Convert smolagents ``ChatMessage`` objects to JSON-friendly dicts."""

    serialised: List[Dict[str, Any]] = []
    for msg in messages:
        if hasattr(msg, "to_dict"):
            serialised.append(msg.to_dict())
        else:
            serialised.append({
                "role": getattr(msg, "role", "unknown"),
                "content": getattr(msg, "content", ""),
            })
    return serialised

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – imperative description
    """Run the agent with the supplied system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the WestRock QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the dialogue & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key (optional if set via env)")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the model API")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    transcript_json = {
        "answer": final_answer,
        "messages": _serialisable_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(transcript_json, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
