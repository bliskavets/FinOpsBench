import argparse
import json
import os
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Import concrete implementation helpers from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisition_targets as _list_acquisition_targets,
    find_acquisition_by_name as _find_acquisition_by_name,
    get_total_purchase_price as _get_total_purchase_price,
    list_components_for_acquisition as _list_components_for_acquisition,
    get_component_amount as _get_component_amount,
    calculate_ratio as _calculate_ratio,
    to_percent as _to_percent,
    average_goodwill_percentage_across_all_acquisitions as _avg_goodwill_pct_all,
)

###############################################################################
#                   Thin wrappers exposed to the language-model agent         #
###############################################################################
# Every wrapper **must** have a fully-fledged docstring with descriptions for
# all parameters so that *smolagents* can auto-generate the JSON schema that
# the model uses for structured tool calls.
###############################################################################


@_tool
def list_acquisition_targets() -> List[str]:
    """Return every acquisition target name present in the database."""

    return _list_acquisition_targets()


@_tool
def find_acquisition_by_name(keyword: str) -> List[Tuple[int, str]]:
    """Search for acquisitions whose target name contains *keyword*.

    Args:
        keyword (str): Sub-string (case-insensitive) expected to appear in the
            target company name – e.g. ``"greenline"``.

    Returns:
        List[Tuple[int, str]]: Tuples of ``(acquisition_id, full_target_name)``.
    """

    return _find_acquisition_by_name(keyword)


@_tool
def get_total_purchase_price(acquisition_id: int) -> float:
    """Fetch the total purchase price for a specific acquisition.

    Args:
        acquisition_id (int): The unique identifier of the acquisition whose
            total purchase price should be retrieved.

    Returns:
        float: Purchase price expressed in U.S. dollars.
    """

    return _get_total_purchase_price(acquisition_id)


@_tool
def list_components_for_acquisition(
    acquisition_id: int, category: Optional[str] = None
) -> List[str]:
    """List component names tied to an acquisition.

    Args:
        acquisition_id (int): Primary-key of the acquisition row.
        category (str, optional): Optional case-insensitive category name (e.g.
            ``"goodwill"``).  If *None*, no category filter is applied.

    Returns:
        List[str]: Component names that satisfy the criteria.
    """

    return _list_components_for_acquisition(acquisition_id, category)


@_tool
def get_component_amount(acquisition_id: int, component_name: str) -> float:
    """Retrieve the dollar amount assigned to *component_name*.

    Args:
        acquisition_id (int): The acquisition's identifier.
        component_name (str): Exact component name – e.g. ``"goodwill"``.

    Returns:
        float: Dollar amount (liabilities may be negative).
    """

    return _get_component_amount(acquisition_id, component_name)


@_tool
def calculate_ratio(numerator: float, denominator: float) -> float:
    """Compute *numerator ÷ denominator*.

    Args:
        numerator (float): The number to be divided (top of the fraction).
        denominator (float): The number by which to divide (bottom of the
            fraction).  Must not be zero.

    Returns:
        float: The resulting ratio.
    """

    return _calculate_ratio(numerator, denominator)


@_tool
def to_percent(ratio: float, decimals: int = 1) -> float:
    """Convert a ratio to a percentage rounded to *decimals* places.

    Args:
        ratio (float): Value such as 0.693.
        decimals (int, optional): Number of decimal places for rounding.

    Returns:
        float: Percentage representation – e.g. 69.3 for 0.693.
    """

    return _to_percent(ratio, decimals)


# ----------------------  Decoy / distraction tool  -------------------------

@_tool
def average_goodwill_percentage_across_all_acquisitions() -> float:
    """Return the *mean* goodwill-to-purchase-price percentage across **all** acquisitions.

    This tool is intentionally *not* required for the current question and
    merely serves as a distractor capability.

    Returns:
        float: Average goodwill percentage across the full acquisitions set.
    """

    return _avg_goodwill_pct_all()


###############################################################################
#                          Build the Tool-Calling agent                        #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure the *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (str, optional): Provider API key.
        api_base (str, optional): Custom base URL for API requests, if any.

    Returns:
        ToolCallingAgent: Ready-to-use agent object.
    """

    tools = [
        list_acquisition_targets,
        find_acquisition_by_name,
        get_total_purchase_price,
        list_components_for_acquisition,
        get_component_amount,
        calculate_ratio,
        to_percent,
        average_goodwill_percentage_across_all_acquisitions,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=2,
        return_full_result=True,
    )


###############################################################################
#                                 CLI entry-point                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=os.environ.get("OPENAI_API_KEY"), help="API key for provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
