import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.tools import tool as make_tool  # decorator helper

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_by_acquirer,
    get_asset_id_in_acquisition,
    get_asset_value_thousands,
    get_asset_useful_life_years,
    compute_straight_line_amortisation,
)

###############################################################################
# Wrapper helpers – expose each function to the LLM with explicit type hints  #
###############################################################################

@make_tool
def list_acquisitions_by_acquirer_tool(acquirer_name: str) -> List[Dict[str, Any]]:
    """Return acquisitions undertaken by a specific company.

    Args:
        acquirer_name: The **legal name** of the acquiring company, e.g.
            "Adobe Inc.".  The match is case-insensitive.

    Returns:
        A list where each element is a dictionary with the keys:
        • ``acquisition_id`` – integer identifier used internally.
        • ``target_name`` – the name of the company acquired.
        • ``close_date`` – the closing date in ISO ``YYYY-MM-DD`` format.
    """
    return list_acquisitions_by_acquirer(acquirer_name)


@make_tool
def get_asset_id_in_acquisition_tool(acquisition_id: int, asset_name_keyword: str) -> Optional[int]:
    """Locate an intangible asset within a particular acquisition.

    Args:
        acquisition_id: Numerical identifier of the acquisition returned by
            ``list_acquisitions_by_acquirer_tool``.
        asset_name_keyword: Case-insensitive substring that must appear in the
            asset's name, e.g. "trademark".

    Returns:
        The ``asset_id`` (integer) of the *first* matching asset, or ``None``
        if no asset name contains the provided keyword.
    """
    return get_asset_id_in_acquisition(acquisition_id, asset_name_keyword)


@make_tool
def get_asset_value_thousands_tool(asset_id: int) -> int:
    """Fetch the acquisition-date fair value for a specific intangible asset.

    Args:
        asset_id: Identifier obtained from ``get_asset_id_in_acquisition_tool``.

    Returns:
        The asset's fair value **expressed in thousands of U.S. dollars**.
    """
    return get_asset_value_thousands(asset_id)


@make_tool
def get_asset_useful_life_years_tool(asset_id: int) -> int:
    """Retrieve the useful life, in years, assigned to an intangible asset.

    Args:
        asset_id: Identifier of the intangible asset.

    Returns:
        Useful life of the asset measured in *years* (integer).
    """
    return get_asset_useful_life_years(asset_id)


@make_tool
def compute_straight_line_amortisation_tool(amount_thousands: int, useful_life_years: int) -> int:
    """Compute yearly amortisation expense using the straight-line method.

    Args:
        amount_thousands: Cost basis of the asset **in thousands of dollars**.
        useful_life_years: The useful life of the asset, in years.

    Returns:
        Yearly amortisation expense, also expressed in thousands of dollars
        (integer division is applied).
    """
    return compute_straight_line_amortisation(amount_thousands, useful_life_years)


###############################################################################
# Agent factory                                                              #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our finance tools."""

    tools = [
        list_acquisitions_by_acquirer_tool,
        get_asset_id_in_acquisition_tool,
        get_asset_value_thousands_tool,
        get_asset_useful_life_years_tool,
        compute_straight_line_amortisation_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # capture reasoning for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI wrapper                                                                #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL, if any")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()