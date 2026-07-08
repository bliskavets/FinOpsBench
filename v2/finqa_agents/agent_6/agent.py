"""agent.py

Fixed version for the *annual-amortisation* synthetic environment.  The
previous revision crashed because the wrappers registered with
`smolagents.tools.tool` did **not** specify explicit return-type hints, and the
library therefore raised `TypeHintParsingException`.

This edition adds the missing type annotations for *all* exposed tools and
simplifies the file by removing an unrelated, duplicate block of distraction
LIBOR / FX code that had slipped in during earlier merges.

CLI arguments
-------------
--system_prompt_file : path to the system prompt text file (created in step 8)
--model_name         : chat-model identifier (default: gpt-3.5-turbo-0613)
--api_key            : (optional) API key for the model backend
--api_base           : (optional) alternate base URL
--output             : file where the agent’s final answer will be written
--output_verbose     : JSON file capturing full reasoning & tool-call history
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# 3rd-party ­– available in the evaluation harness
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as _tool  # type: ignore

# Domain-specific helpers from our augmented toolset
from tools_augmented import (
    list_all_intangible_categories,
    get_category_id,
    list_all_acquisitions,
    get_total_amount_for_acquisition,
    get_total_amount_for_category,
    get_all_amortisation_periods_for_category,
    get_max_amortisation_period_for_category,
    get_average_period_for_category,
    list_intangibles_for_category,
)

###############################################################################
# Tool wrappers – *each* now sports an explicit return-type annotation        #
###############################################################################


@_tool
def list_all_intangible_categories_tool() -> List[str]:  # noqa: D401
    """Return every intangible category present in the database.

    Returns:
        List[str]: Sorted list such as ``["customer_related", "network_location", …]``.
    """

    return list_all_intangible_categories()


@_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Translate a human-readable category name to its internal numeric id.

    Args:
        category_name: E.g. ``"customer_related"``.

    Returns:
        int: Primary-key id for the category in the DB.
    """

    return get_category_id(category_name)


@_tool
def list_all_acquisitions_tool() -> List[str]:  # noqa: D401
    """Return list of acquisition identifiers.

    Returns:
        List[str]: Something like ``["MX_MAIN", "MX_SECONDARY", …]``.
    """

    return list_all_acquisitions()


@_tool
def get_total_amount_for_acquisition_tool(acquisition_id: str) -> float:  # noqa: D401
    """Total intangible *amount_million* for a given acquisition.

    Args:
        acquisition_id: Acquisition identifier.

    Returns:
        float: Aggregate amount in USD millions.
    """

    return get_total_amount_for_acquisition(acquisition_id)


@_tool
def get_total_amount_for_category_tool(category_name: str) -> float:  # noqa: D401
    """Aggregate *amount_million* over **all acquisitions** for a category.

    Args:
        category_name: Intangible category.

    Returns:
        float: USD millions.
    """

    return get_total_amount_for_category(category_name)


@_tool
def get_all_amortisation_periods_for_category_tool(category_name: str) -> List[int]:  # noqa: D401
    """List distinct amortisation periods (years) recorded for a category.

    Args:
        category_name: Intangible category.

    Returns:
        List[int]: Sorted unique periods.
    """

    return get_all_amortisation_periods_for_category(category_name)


@_tool
def get_max_amortisation_period_for_category_tool(category_name: str) -> int:  # noqa: D401
    """Return the *longest* amortisation period for a category.

    Args:
        category_name: Intangible category.

    Returns:
        int: Years.
    """

    return get_max_amortisation_period_for_category(category_name)


@_tool
def get_average_period_for_category_tool(category_name: str) -> float:  # noqa: D401
    """Return the *average* amortisation period for a category (distractor).

    Args:
        category_name: Intangible category.

    Returns:
        float: Mean period in years.
    """

    return get_average_period_for_category(category_name)


@_tool
def list_intangibles_for_category_tool(category_name: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Return verbose per-record details for intangibles in a category.

    Args:
        category_name: Intangible category.

    Returns:
        List[Dict[str, Any]]: Each dict has keys ``acquisition_id``,
        ``amount_million`` and ``years``.
    """

    return list_intangibles_for_category(category_name)


###############################################################################
# Helper – build the configured ToolCallingAgent                             #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired up with all wrappers above."""

    tools = [
        list_all_intangible_categories_tool,
        get_category_id_tool,
        list_all_acquisitions_tool,
        get_total_amount_for_acquisition_tool,
        get_total_amount_for_category_tool,
        get_all_amortisation_periods_for_category_tool,
        get_max_amortisation_period_for_category_tool,
        get_average_period_for_category_tool,
        list_intangibles_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,         # optimal plan < 6; give some head-room
        verbosity_level=20,   # so evaluation can inspect reasoning chain
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run amortisation QA agent (tool-calling)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model backend")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the model backend")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build agent & obtain answer
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
