import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

###############################################################################
#  Domain-specific helper imports                                             #
###############################################################################
from tools_augmented import (
    compute_annual_amortization,
    describe_acquisition,
    get_intangible_amount,
    get_ppa_item_value,
    get_useful_life,
    list_acquisitions,
    list_intangible_categories,
    total_intangible_amount,
)

###############################################################################
#  Tool wrappers – each function **must** have Google-style ``Args`` docs      #
###############################################################################


@_make_tool
def compute_annual_amortization_tool(amount_millions: float, useful_life_years: int) -> float:
    """Return the annual straight-line amortisation expense (in millions).

    Args:
        amount_millions: Cost of the intangible asset, expressed in **millions** of
            US dollars.
        useful_life_years: The useful life of the asset in **years** over which it
            is amortised on a straight-line basis.

    Returns:
        The annual amortisation expense, truncated (floored) to one decimal
        place, as a ``float``.
    """
    return compute_annual_amortization(amount_millions, useful_life_years)


@_make_tool
def describe_acquisition_tool(acquisition_name: str) -> str:
    """Return a concise textual description of an acquisition.

    Args:
        acquisition_name: Exact name of the acquisition whose description is
            requested.

    Returns:
        A short narrative describing the acquisition.
    """
    return describe_acquisition(acquisition_name)


@_make_tool
def get_intangible_amount_tool(acquisition_name: str, category: str) -> float:
    """Return the carrying amount of an intangible-asset category (in millions).

    Args:
        acquisition_name: Name of the acquisition to inspect.
        category: Intangible-asset category (e.g. ``"customer-related"``).

    Returns:
        Amount in millions of US dollars for the requested category.
    """
    return get_intangible_amount(acquisition_name, category)


@_make_tool
def get_ppa_item_value_tool(acquisition_name: str, item: str) -> float:
    """Return the amount (in millions) of a PPA line item for an acquisition.

    Args:
        acquisition_name: Name of the acquisition.
        item: Purchase-price-allocation line item (for example
            ``"intangible assets"`` or ``"goodwill"``).

    Returns:
        Amount in millions of US dollars corresponding to the requested item.
    """
    return get_ppa_item_value(acquisition_name, item)


@_make_tool
def get_useful_life_tool(category: str) -> int:
    """Return the straight-line useful life (years) for an intangible category.

    Args:
        category: Intangible-asset category whose useful life is sought.

    Returns:
        Useful life in years (integer).
    """
    return get_useful_life(category)


@_make_tool
def list_acquisitions_tool() -> List[str]:
    """List the names of all acquisitions present in the database.

    Returns:
        A list of acquisition names ordered by closing date.
    """
    return list_acquisitions()


@_make_tool
def list_intangible_categories_tool(acquisition_name: str) -> List[str]:
    """List intangible-asset categories recognised in a given acquisition.

    Args:
        acquisition_name: Name of the acquisition.

    Returns:
        Alphabetically sorted list of intangible-asset categories.
    """
    return list_intangible_categories(acquisition_name)


@_make_tool
def total_intangible_amount_tool(acquisition_name: str, categories: List[str]) -> float:
    """Return the combined amount (in millions) for several categories.

    Args:
        acquisition_name: Target acquisition.
        categories: List of intangible-asset categories whose amounts should be
            summed.

    Returns:
        Total amount in millions of US dollars, rounded to two decimals.
    """
    return total_intangible_amount(acquisition_name, categories)

###############################################################################
#  Agent factory                                                              #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the financial-analysis toolset.

    Args:
        model_name: Hugging Face or OpenAI chat-model identifier.
        api_key: API key for the LLM provider (if required).
        api_base: Optional alternative API base URL.

    Returns:
        An initialised ``ToolCallingAgent`` ready for inference.
    """
    tools = [
        compute_annual_amortization_tool,
        describe_acquisition_tool,
        get_intangible_amount_tool,
        get_ppa_item_value_tool,
        get_useful_life_tool,
        list_acquisitions_tool,
        list_intangible_categories_tool,
        total_intangible_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#  CLI entry-point                                                            #
###############################################################################

def main() -> None:
    """Run the LLM agent and persist both the plain answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's *answer*.")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture full agent run.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider.")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL, if any.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "answer": run_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
