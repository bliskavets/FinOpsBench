import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic helpers (augmented tool set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_total_unconditional_purchase_obligations,
    list_obligation_categories,
    get_obligation_items_for_category,
    get_yearly_purchase_obligation,
    average_non_total_yearly_obligations,
    list_all_obligation_items,
    get_total_for_category,
)

###############################################################################
#                               Tool wrappers                                 #
# ---------------------------------------------------------------------------#
# Each helper is wrapped in @make_tool so that the LLM can call it via         #
# smolagents. **Importantly**, every wrapper MUST provide *explicit* type      #
# hints for both arguments *and* return value – otherwise smolagents raises a  #
# TypeHintParsingException.                                                    #
###############################################################################


@make_tool
def get_total_unconditional_purchase_obligations_tool() -> float:
    """Return the *aggregate* unconditional purchase-obligation amount (all years).

    Returns:
        float: Total unconditional purchase obligations (USD millions).
    """
    return get_total_unconditional_purchase_obligations()


@make_tool
def list_obligation_categories_tool() -> List[str]:
    """List every high-level obligation category present in the database.

    Returns:
        List[str]: Category names such as "helium", "hyco", etc.
    """
    return list_obligation_categories()


@make_tool
def get_obligation_items_for_category_tool(category_name: str) -> List[Dict[str, Any]]:
    """Retrieve obligation items for the specified *category*.

    Args:
        category_name (str): Name of the obligation category (e.g. "helium").

    Returns:
        List[dict]: Each dict contains ``description`` (str) and ``amount`` (float).
    """
    return get_obligation_items_for_category(category_name)


# ----------------------------- auxiliary / decoy --------------------------- #

@make_tool
def get_yearly_purchase_obligation_tool(year: str) -> float:
    """Return the unconditional purchase-obligation amount for a selected year.

    Args:
        year (str): Year label (e.g. "2019", "thereafter", or "total").

    Returns:
        float: Obligation amount for the specified year (USD millions).
    """
    return get_yearly_purchase_obligation(year)


@make_tool
def average_non_total_yearly_obligations_tool() -> float:
    """Compute the arithmetic mean of yearly obligations from 2017–2021 plus
    the "thereafter" bucket (excludes the overall total).

    Returns:
        float: Average obligation amount (USD millions).
    """
    return average_non_total_yearly_obligations()


@make_tool
def list_all_obligation_items_tool() -> List[Tuple[str, str, float]]:
    """Return all obligation items irrespective of category (for exploration).

    Returns:
        List[Tuple[str, str, float]]: Tuples of (category_name, description, amount).
    """
    return list_all_obligation_items()


@make_tool
def get_total_for_category_tool(category_name: str) -> float:
    """Return the sum of obligation amounts within *category_name*.

    Args:
        category_name (str): Obligation category to aggregate (e.g. "hyco").

    Returns:
        float: Total amount for the category (USD millions).
    """
    return get_total_for_category(category_name)

###############################################################################
#                               Agent factory                                 #
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a *ToolCallingAgent* wired to the toolbox."""

    tools = [
        get_total_unconditional_purchase_obligations_tool,
        list_obligation_categories_tool,
        get_obligation_items_for_category_tool,
        get_yearly_purchase_obligation_tool,
        average_non_total_yearly_obligations_tool,
        list_all_obligation_items_tool,
        get_total_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )
    return agent

###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:
    """Run the financial-analysis agent with the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if using a proxy)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt --------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent ---------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()