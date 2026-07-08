import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our *augmented* tool layer            
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_agreements_for_year,
    filter_agreements,
    get_coverage_layers_for_agreement,
    total_coverage_from_layers,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################

@make_tool
def list_agreements_for_year_tool(year: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Return **all** reinsurance agreements executed during *year*.

    Args:
        year (int): Calendar year, e.g. ``2014``.

    Returns:
        List[Dict[str, Any]]: One dictionary per row in the ``agreements``
        table.  Each dict exposes the raw columns (``id, agreement_date, …``).
    """
    return list_agreements_for_year(year)


@make_tool
def get_secured_agreements_for_year_tool(year: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Return **only** the agreements whose status equals ``'secured'``.

    Args:
        year (int): Calendar year, e.g. ``2014``.

    Returns:
        List[Dict[str, Any]]: Agreements signed in *year* whose ``status`` is
        exactly ``'secured'``.
    """
    all_agrs = list_agreements_for_year(year)
    return filter_agreements(all_agrs, status="secured")


@make_tool
def get_coverage_layers_for_agreement_tool(agreement_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """Fetch every coverage layer tied to a particular agreement.

    Args:
        agreement_id (int): Primary-key identifier of the agreement.

    Returns:
        List[Dict[str, Any]]: One dictionary per row in ``coverage_layers`` for
        the specified *agreement_id*.
    """
    return get_coverage_layers_for_agreement(agreement_id)


@make_tool
def get_total_coverage_for_agreement_tool(agreement_id: int) -> int:  # noqa: D401
    """Return the *sum* of ``coverage_thousand`` across all layers.

    Args:
        agreement_id (int): Agreement identifier (foreign-key into
            ``coverage_layers.agreement_id``).

    Returns:
        int: Total coverage for the agreement, expressed in **thousands** of
        US dollars.
    """
    layers = get_coverage_layers_for_agreement(agreement_id)
    return total_coverage_from_layers(layers)


@make_tool
def sum_int_list_tool(numbers: List[int]) -> int:  # noqa: D401
    """Return the arithmetic sum of a list of integers.

    Args:
        numbers (List[int]): A list containing integers.

    Returns:
        int: The sum of all values in *numbers*.
    """
    return sum(numbers)

###############################################################################
#                            AGENT FACTORY FUNCTION                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and wire-up a *smolagents* ToolCallingAgent."""

    toolset = [
        list_agreements_for_year_tool,
        get_secured_agreements_for_year_tool,
        get_coverage_layers_for_agreement_tool,
        get_total_coverage_for_agreement_tool,
        sum_int_list_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the synthetic environment and save its answer."""

    parser = argparse.ArgumentParser(description="Run the LLM agent on the synthetic reinsurance environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt file")
    parser.add_argument("--output", required=True, help="Destination file for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if env-configured)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(result.output).strip())

    verbose_payload = {
        "output": result.output,
        "messages": [repr(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
