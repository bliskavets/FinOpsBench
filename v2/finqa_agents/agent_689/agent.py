import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    list_reserve_types as _list_reserve_types,
    list_regions as _list_regions,
    get_reserve_amount as _get_reserve_amount,
    sum_values as _sum_values,
    calculate_percentage as _calculate_percentage,
    get_random_financial_tip as _get_random_financial_tip,
)

###############################################################################
# smolagents – tool wrappers                                                  #
# ---------------------------------------------------------------------------
# Each wrapper only delegates to the underlying implementation but *must* have
# a docstring that documents *all* parameters so that smolagents can generate
# a JSON schema for OpenAI function-calling.                                  #
###############################################################################

@_tool
def list_companies() -> List[str]:
    """Return the list of all company names present in the database.

    Returns:
        List[str]: Alphabetically sorted company names.
    """
    return _list_companies()


@_tool
def list_reserve_types() -> List[str]:
    """Return all reserve-type labels available in the database.

    Returns:
        List[str]: Reserve-type identifiers such as ``"proved_undeveloped"``.
    """
    return _list_reserve_types()


@_tool
def list_regions(company: str, year: int, reserve_type: str) -> List[str]:
    """List geographic regions for which data exist under the specified keys.

    Args:
        company (str): Company name (e.g. ``"Devon Energy"``).
        year (int): Calendar year (e.g. ``2013``).
        reserve_type (str): Reserve-type label (e.g. ``"proved_undeveloped"``).

    Returns:
        List[str]: Region names that satisfy the filter.
    """
    return _list_regions(company, year, reserve_type)


@_tool
def get_reserve_amount(company: str, year: int, region: str, reserve_type: str) -> int:
    """Retrieve the reserve amount for a concrete company/year/region/type.

    Args:
        company (str): Company name.
        year (int): Calendar year.
        region (str): Geographic region.
        reserve_type (str): Reserve-type label.

    Returns:
        int: Quantity expressed in **MMBOE**.
    """
    return _get_reserve_amount(company, year, region, reserve_type)


@_tool
def sum_values(values: List[int]) -> int:
    """Return the arithmetic sum of *values*.

    Args:
        values (List[int]): A list of integers.

    Returns:
        int: The summed value.
    """
    return _sum_values(values)


@_tool
def calculate_percentage(numerator: int, denominator: int, decimals: int = 0) -> str:
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator (int): Numerator of the fraction.
        denominator (int): Denominator of the fraction.
        decimals (int, optional): Number of decimal places to keep. Defaults to 0.

    Returns:
        str: Formatted percentage (e.g. ``"37%"``).
    """
    return _calculate_percentage(numerator, denominator, decimals)


@_tool
def get_random_financial_tip() -> str:
    """Return a random, irrelevant financial tip.

    Returns:
        str: A short sentence of advice (pure distraction).
    """
    return _get_random_financial_tip()

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to all wrappers defined above.

    Args:
        model_name (str): Chat-model ID (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Optional custom endpoint.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_companies,
        list_reserve_types,
        list_regions,
        get_reserve_amount,
        sum_values,
        calculate_percentage,
        get_random_financial_tip,  # ← distractor
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided prompt and store its answer."""

    parser = argparse.ArgumentParser(description="Run the reserves-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path where the agent's reasoning/tool calls will be stored (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Provider API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run --------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
