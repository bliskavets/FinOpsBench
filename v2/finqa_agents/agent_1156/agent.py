import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel  # type: ignore
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _tool  # decorator used by *smolagents*

# ---------------------------------------------------------------------------
# Domain-specific business-combination helpers coming from our toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_percentage,
    find_acquisitions_by_country,
    get_amount_for_category,
    list_all_acquisitions,
    list_categories_by_classification,
    list_categories_for_acquisition,
    sum_liabilities,
)

###############################################################################
#                             TOOL WRAPPERS                                   #
###############################################################################
# The LLM can only call functions that are wrapped with the @_tool decorator
# (which attaches JSON-schema metadata understood by *smolagents*).  The
# underlying business logic lives in tools_augmented.py – here we merely expose
# a strongly-documented façade.
###############################################################################


@_tool
def list_all_acquisitions_tool() -> List[str]:
    """Return every acquisition name stored in the system."""

    return list_all_acquisitions()


@_tool
def find_acquisitions_by_country_tool(country: str) -> List[str]:
    """Return acquisition names located in *country*.

    Args:
        country: Country name (case-insensitive), e.g. "Russia".
    Returns:
        A list of acquisition names situated in the given country.
    """

    return find_acquisitions_by_country(country)


@_tool
def list_categories_for_acquisition_tool(acquisition_name: str) -> List[str]:
    """List all purchase-price-allocation categories for *acquisition_name*.

    Args:
        acquisition_name: Exact acquisition name as stored in the database.
    Returns:
        A list of category names (strings) associated with the acquisition.
    """

    return list_categories_for_acquisition(acquisition_name)


@_tool
def get_amount_for_category_tool(acquisition_name: str, category_name: str) -> int:
    """Fetch the amount recorded for *category_name* within *acquisition_name*.

    Args:
        acquisition_name: Name of the acquisition.
        category_name: PPA category name (case-insensitive).
    Returns:
        Amount in *thousands* of USD.  Liabilities are negative.
    """

    return get_amount_for_category(acquisition_name, category_name)


@_tool
def calculate_percentage_tool(numerator: int, denominator: int, rounding: str = "nearest_int") -> str:
    """Express *numerator* as a percentage of *denominator*.

    Args:
        numerator: Numerator value.
        denominator: Denominator value (must be non-zero).
        rounding: Rounding mode – currently only "nearest_int" supported.
    Returns:
        Percentage formatted as a string, e.g. "36%".
    """

    return calculate_percentage(numerator, denominator, rounding)


@_tool
def list_categories_by_classification_tool(classification: str) -> List[str]:
    """Return category names that belong to *classification*.

    Args:
        classification: Either "asset" or "liability" (case-insensitive).
    Returns:
        List of category names matching the classification.
    """

    return list_categories_by_classification(classification)


@_tool
def sum_liabilities_tool(acquisition_name: str) -> int:
    """Return the total of all liability line-items for the acquisition.

    Args:
        acquisition_name: Name of the acquisition.
    Returns:
        Sum of liability amounts (negative integer).
    """

    return sum_liabilities(acquisition_name)


###############################################################################
#                               AGENT FACTORY                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to our wrappers.

    Args:
        model_name: Chat-model identifier (defaults to OpenAI gpt-3.5-turbo-0613).
        api_key: Optional API key for the provider.
        api_base: Optional custom base URL.
    Returns:
        Configured ToolCallingAgent ready for interaction.
    """

    tools = [
        list_all_acquisitions_tool,
        find_acquisitions_by_country_tool,
        list_categories_for_acquisition_tool,
        get_amount_for_category_tool,
        calculate_percentage_tool,
        list_categories_by_classification_tool,
        sum_liabilities_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean; full trace captured separately
        return_full_result=True,
    )
    return agent


###############################################################################
#                                  CLI                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose trace for debugging
    verbose_payload = {
        "answer": result.output.strip(),
        "history": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
