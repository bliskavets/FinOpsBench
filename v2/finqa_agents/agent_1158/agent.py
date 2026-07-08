import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Union

from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_by_acquirer,
    list_line_items_for_acquisition,
    get_amount_for_item,
    compute_percentage,
    get_total_purchase_price,
)

###############################################################################
# Each helper is wrapped as a smolagents-compatible tool.  The @tool decorator
# requires *both* Google-style docstrings and explicit **return-type hints** –
# the latter was missing in the previous version and caused a runtime error.
###############################################################################


@_make_tool
def list_acquisitions_by_acquirer_tool(acquirer: str) -> List[Dict[str, Union[int, str, float]]]:
    """Return acquisitions for a given *acquirer* name.

    Args:
        acquirer: Company name to search for (case-insensitive).

    Returns:
        A list where each element is a dict with the keys
        ``id, acquirer, target, announcement_year, total_price``.
    """
    return list_acquisitions_by_acquirer(acquirer)


@_make_tool
def list_line_items_for_acquisition_tool(acquisition_id: int) -> List[Tuple[str, float]]:
    """Return the purchase-price allocation for one acquisition.

    Args:
        acquisition_id: Primary-key ID of the acquisition returned by
            *list_acquisitions_by_acquirer_tool*.

    Returns:
        A list of (item, amount) tuples, where *amount* is expressed in
        millions of USD.
    """
    return list_line_items_for_acquisition(acquisition_id)


@_make_tool
def get_amount_for_item_tool(acquisition_id: int, item_name: str) -> Optional[float]:
    """Return the numeric amount for a single line-item.

    Args:
        acquisition_id: Primary-key ID of the acquisition of interest.
        item_name: Exact label of the line-item (e.g., "goodwill"). Case is
            ignored.

    Returns:
        The amount in millions of USD, or ``None`` if the item is not found.
    """
    return get_amount_for_item(acquisition_id, item_name)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 0) -> str:
    """Compute *part / whole* and format as a percentage string.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.
        decimals: Number of decimal places to include (defaults to 0 for an
            integer percentage).

    Returns:
        A string such as "71%" or "71.2%" depending on *decimals*.
    """
    return compute_percentage(part, whole, decimals)


@_make_tool
def get_total_purchase_price_tool(acquisition_id: int) -> Optional[float]:
    """Return the headline consideration paid for an acquisition (decoy).

    Args:
        acquisition_id: Primary-key ID of the acquisition.

    Returns:
        The purchase price in millions of USD, or ``None`` if the acquisition
        cannot be found.
    """
    return get_total_purchase_price(acquisition_id)


# ---------------------------------------------------------------------------
# Factory function that builds a ToolCallingAgent wired to all tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ready-to-run *ToolCallingAgent* instance.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: OpenAI (or compatible) API key.
        api_base: Alternate base URL if using a proxy.

    Returns:
        A fully configured *ToolCallingAgent*.
    """
    tools = [
        list_acquisitions_by_acquirer_tool,
        list_line_items_for_acquisition_tool,
        get_amount_for_item_tool,
        compute_percentage_tool,
        get_total_purchase_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # generous reasoning budget
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – conforms to assignment specification
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM-powered finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent’s reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name to use via the OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or set OPENAI_API_KEY env var)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI-compatible base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent --------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs --------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # Serialise verbose payload (messages may be pydantic models → use model_dump)
    ser_messages = []
    for m in agent_result.messages:
        if hasattr(m, "model_dump"):
            ser_messages.append(m.model_dump())
        else:
            ser_messages.append(str(m))

    verbose_payload = {
        "output": agent_result.output,
        "messages": ser_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
