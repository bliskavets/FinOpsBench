import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _tool  # decorator supplied by smolagents

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_acquisition_ids_by_target,
    get_total_consideration_thousands,
    get_allocation_amount_thousands,
    sum_amounts,
    calculate_percentage,
    list_intangible_breakdown,
    list_allocation_line_items,
    get_average_amort_years_for_intangibles,
)

# ---------------------------------------------------------------------------
# Each helper is wrapped with the `@tool` decorator so that smol-agents can
# expose it to the LLM.  IMPORTANT:  The decorator requires that every *named
# parameter* in the Python signature also appears in the docstring under an
# "Args:" section (or similar).  Failing to do so raises a
# `DocstringParsingException`, which is what caused the previous crash.
# ---------------------------------------------------------------------------


@_tool
def find_acquisition_ids_by_target_tool(target_company: str) -> List[int]:
    """Return ID(s) of acquisitions whose *target_company* matches the input.

    Args:
        target_company: The exact (case-insensitive) name of the company that
            was acquired (e.g., "SpringSoft").

    Returns:
        A list of integer acquisition IDs.  The list may contain more than one
        element if multiple acquisitions share the same target name.
    """
    return find_acquisition_ids_by_target(target_company)


@_tool
def get_total_consideration_thousands_tool(acquisition_id: int) -> int:
    """Retrieve the *total purchase consideration* for a specific acquisition.

    Args:
        acquisition_id: The primary-key ID that identifies the acquisition in
            the database.

    Returns:
        Total purchase consideration expressed in *thousands* of U.S. dollars.
    """
    return get_total_consideration_thousands(acquisition_id)


@_tool
def get_allocation_amount_thousands_tool(acquisition_id: int, line_item: str) -> int:
    """Return the amount booked to a single *purchase-price-allocation* line item.

    Args:
        acquisition_id: Database ID of the acquisition.
        line_item: The name of the allocation line item (e.g., "goodwill",
            "identifiable_intangibles_assets_acquired").  Case-insensitive.

    Returns:
        The requested amount in thousands of U.S. dollars.
    """
    return get_allocation_amount_thousands(acquisition_id, line_item)


@_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integer *amounts*.

    Args:
        amounts: A list of integer values (each assumed to be expressed in the
            same unit of measure).

    Returns:
        The sum of the supplied amounts.
    """
    return sum_amounts(amounts)


@_tool
def calculate_percentage_tool(part: int, whole: int) -> str:
    """Compute `part / whole` as a percentage string rounded to the nearest integer.

    Args:
        part: The numerator of the fraction.
        whole: The denominator of the fraction.  Must be non-zero.

    Returns:
        A string such as "85%".
    """
    return calculate_percentage(part, whole)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools – *not required* by the optimal plan but
# provided to increase the search space for the agent.
# ---------------------------------------------------------------------------


@_tool
def list_intangible_breakdown_tool(acquisition_id: int) -> List[Dict[str, Any]]:
    """Provide a granular breakdown of identifiable intangible assets.

    Args:
        acquisition_id: Database ID for the acquisition of interest.

    Returns:
        A list of dictionaries with keys ``intang_type``, ``amort_years`` and
        ``amount_thousands``.
    """
    return list_intangible_breakdown(acquisition_id)


@_tool
def list_allocation_line_items_tool(acquisition_id: int) -> List[str]:
    """List all allocation line-item descriptors for an acquisition (noise).

    Args:
        acquisition_id: Primary-key ID of the acquisition.

    Returns:
        A list of strings naming each line item present in the allocation
        table for the specified acquisition.
    """
    return list_allocation_line_items(acquisition_id)


@_tool
def get_average_amort_years_for_intangibles_tool(acquisition_id: int) -> float:
    """Return the average amortisation period (years) for an acquisition’s intangibles.

    Args:
        acquisition_id: Database ID of the acquisition.

    Returns:
        Average number of years over which the identifiable intangible assets
        are amortised.  This is *not* needed for the core percentage question.
    """
    return get_average_amort_years_for_intangibles(acquisition_id)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a smol-agents ToolCallingAgent wired to all of our tools.

    Args:
        model_name: The chat model to use (e.g., "gpt-3.5-turbo-0613").
        api_key: API key for the provider (OpenAI-compatible).
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        An instantiated ToolCallingAgent ready to be invoked via `.run()`.
    """
    tool_objects: List[Tool] = [
        find_acquisition_ids_by_target_tool,
        get_total_consideration_thousands_tool,
        get_allocation_amount_thousands_tool,
        sum_amounts_tool,
        calculate_percentage_tool,
        # Distractor tools
        list_intangible_breakdown_tool,
        list_allocation_line_items_tool,
        get_average_amort_years_for_intangibles_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Synopsys-SpringSoft QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "agent_messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
