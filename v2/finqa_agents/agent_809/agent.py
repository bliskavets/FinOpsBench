import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the eval env *must* provide this
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_acquisition_id,
    get_total_purchase_allocation,
    get_allocation_item_amount,
    list_allocation_items,
    calculate_percentage,
    get_latest_fx_rate,  # distractor
    get_recent_headlines,  # distractor
)

DB_PATH = "synthetic_finance.db"  # must match path used inside tools_augmented

###############################################################################
# Utility: ensure the DB exists before the LLM starts calling the tools
###############################################################################

def _ensure_database_present() -> None:
    """Generate the augmented synthetic database on-the-fly if it is missing."""

    if os.path.exists(DB_PATH):
        return  # nothing to do – already there

    generator_script = Path(__file__).with_name("synthetic_db_generator_augmented.py")
    subprocess.run([sys.executable, str(generator_script), "--output", DB_PATH], check=True)

###############################################################################
# Thin wrappers converting Python callables ➜ smolagents.Tool objects
###############################################################################


@_tool
def list_acquisitions_tool() -> List[str]:
    """Return the names of all acquisitions recorded in the ledger."""

    return list_acquisitions()


@_tool
def get_acquisition_id_tool(acquisition_name: str) -> int:
    """Resolve an acquisition name to its internal id.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).

    Returns:
        Numeric identifier of the acquisition inside the database.
    """

    return get_acquisition_id(acquisition_name)


@_tool
def get_total_purchase_allocation_tool(acquisition_id: int) -> int:
    """Return the total purchase allocation for a given acquisition.

    Args:
        acquisition_id: Internal numeric id obtained from ``get_acquisition_id_tool``.

    Returns:
        Total purchase allocation in USD.
    """

    return get_total_purchase_allocation(acquisition_id)


@_tool
def get_allocation_item_amount_tool(acquisition_id: int, item_name: str) -> int:
    """Return the USD amount assigned to a specific allocation item.

    Args:
        acquisition_id: Internal numeric acquisition id.
        item_name: Allocation item name (e.g. "goodwill").

    Returns:
        Amount in USD assigned to that item.
    """

    return get_allocation_item_amount(acquisition_id, item_name)


@_tool
def calculate_percentage_tool(numerator: int, denominator: int) -> str:
    """Compute *numerator / denominator* as a whole-number percentage string.

    Args:
        numerator: The top value in the fraction.
        denominator: The bottom value in the fraction (cannot be zero).

    Returns:
        Percentage formatted as a string with a trailing '%', rounded to the
        nearest whole number.
    """

    return calculate_percentage(numerator, denominator)

# -------------------------------  Distractor tools  -------------------------


@_tool
def list_allocation_items_tool(acquisition_id: int) -> List[Tuple[str, int]]:
    """Return every (item_name, amount) pair for an acquisition.

    Args:
        acquisition_id: Internal numeric acquisition id.

    Returns:
        List of tuples ``(item_name, amount)``. Primarily for exploration.
    """

    return list_allocation_items(acquisition_id)


@_tool
def get_latest_fx_rate_tool(currency: str) -> float:
    """Return the most recent USD exchange rate for *currency* (distractor).

    Args:
        currency: ISO currency code, e.g. 'EUR'.

    Returns:
        Latest FX rate (float) from the dataset.
    """

    return get_latest_fx_rate(currency)


@_tool
def get_recent_headlines_tool(acquisition_name: str, limit: int = 3) -> List[str]:
    """Return recent news headlines for the given acquisition (distractor).

    Args:
        acquisition_name: Name of the acquisition.
        limit: Maximum number of headlines to return.

    Returns:
        List of recent headlines (strings).
    """

    return get_recent_headlines(acquisition_name, limit)

###############################################################################
# Agent construction helper
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance-domain tools."""

    tool_objects: List[Tool] = [
        list_acquisitions_tool,
        get_acquisition_id_tool,
        get_total_purchase_allocation_tool,
        get_allocation_item_amount_tool,
        calculate_percentage_tool,
        # –– extras below are distractions
        list_allocation_items_tool,
        get_latest_fx_rate_tool,
        get_recent_headlines_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent and persist its answer & reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the goodwill-percentage QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed trace & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 0️⃣  Make sure the DB is available for the tool calls
    _ensure_database_present()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
