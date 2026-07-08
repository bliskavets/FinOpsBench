import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_snapshot_dates as _list_available_snapshot_dates,
    list_regions as _list_regions,
    describe_region as _describe_region,
    list_commitment_categories as _list_commitment_categories,
    list_categories_for_snapshot as _list_categories_for_snapshot,
    get_commitment_amount_millions as _get_commitment_amount_millions,
    get_region_total_for_snapshot as _get_region_total_for_snapshot,
    category_exists as _category_exists,
)

# ---------------------------------------------------------------------------
# Wrap each helper with smolagents' @tool decorator.  IMPORTANT: the docstring
# *must* mention every argument so that smolagents can build the JSON schema.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_snapshot_dates() -> List[str]:
    """Return every accounting snapshot date that exists in the database.

    Returns:
        A list of snapshot dates (format: YYYY-MM-DD) sorted in ascending order.
    """

    return _list_available_snapshot_dates()


@_make_tool
def list_regions() -> List[str]:
    """Return the recognised geographic *region codes*.

    Returns:
        A list of region codes such as ``["US", "OutsideUS", ...]``.
    """

    return _list_regions()


@_make_tool
def describe_region(region_code: str) -> str:
    """Return the human-readable name of a region.

    Args:
        region_code: The short region code (e.g. ``"US"``).

    Returns:
        The descriptive region name (e.g. ``"United States"``).
    """

    return _describe_region(region_code)


@_make_tool
def list_commitment_categories() -> List[str]:
    """Return *all* commitment category names registered in the system.

    Returns:
        A sorted list of commitment-category names.
    """

    return _list_commitment_categories()


@_make_tool
def list_categories_for_snapshot(date: str) -> List[str]:
    """Return the set of commitment categories that have data for *date*.

    Args:
        date: Accounting snapshot date in ``YYYY-MM-DD`` format.

    Returns:
        A list of category names that contain any data for the supplied date.
    """

    return _list_categories_for_snapshot(date)


@_make_tool
def get_commitment_amount_millions(date: str, category: str, region_code: str) -> int:
    """Return the numeric amount for a single (date, category, region).

    Args:
        date: Snapshot date (``YYYY-MM-DD``).
        category: Commitment category name.
        region_code: Region code, such as ``"US"`` or ``"OutsideUS"``.

    Returns:
        The amount expressed in *millions of USD*.
    """

    return _get_commitment_amount_millions(date, category, region_code)


@_make_tool
def get_region_total_for_snapshot(date: str, region_code: str) -> int:
    """Return the aggregate amount across *all* categories for a region.

    Args:
        date: Snapshot date (``YYYY-MM-DD``).
        region_code: Region code for which to aggregate amounts.

    Returns:
        The total amount (USD millions) summed across every category for the
        specified (date, region) pair.
    """

    return _get_region_total_for_snapshot(date, region_code)


@_make_tool
def category_exists(category_name: str) -> bool:
    """Check whether a commitment category is recognised by the system.

    Args:
        category_name: The exact commitment category name to look up.

    Returns:
        ``True`` if the category is present, otherwise ``False``.
    """

    return _category_exists(category_name)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent instance wired with the above tools.
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent with our tools.

    Args:
        model_name: Name / identifier of the chat model.
        api_key: API key for the model provider (OpenAI-compatible).
        api_base: Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for execution.
    """

    tool_objects = [
        list_available_snapshot_dates,
        list_regions,
        describe_region,
        list_commitment_categories,
        list_categories_for_snapshot,
        get_commitment_amount_millions,
        get_region_total_for_snapshot,
        category_exists,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,       # generous step budget
        verbosity_level=20, # include tool invocation details in verbose log
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – parse args, run agent, persist outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the Citigroup credit-commitment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (OpenAI style)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt that embeds the scenario & question
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist the outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
