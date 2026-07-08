import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict

# ---------------------------------------------------------------------------
# Third-party dependency:  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents` before executing this file."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python functions (imported from our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_ending_unrecognized_tax_benefit_balance,
    get_beginning_unrecognized_tax_benefit_balance,
    get_unrecognized_tax_benefit_movements,
    get_total_unrecognized_tax_benefit_movements,
    list_fiscal_years_with_balance_data,
    get_stock_repurchases_summary,
)

###############################################################################
# Tool wrappers – expose the Python functions to the LLM via smolagents       #
###############################################################################

@_tool
def get_ending_unrecognized_tax_benefit_balance_tool(fiscal_year: int) -> int:
    """Return the year-end balance (in thousands of USD) of unrecognised tax
    benefits for *fiscal_year*.

    Args:
        fiscal_year (int): The fiscal year whose closing balance is requested
            (e.g. ``2007``).

    Returns:
        int: Year-end balance expressed in thousands of dollars.
    """
    return get_ending_unrecognized_tax_benefit_balance(fiscal_year)


@_tool
def get_beginning_unrecognized_tax_benefit_balance_tool(fiscal_year: int) -> int:
    """Return the opening balance (in thousands of USD) for *fiscal_year*.

    Internally, this is simply the prior year’s closing balance.

    Args:
        fiscal_year (int): The year whose beginning balance is desired
            (e.g. ``2007``).

    Returns:
        int: Beginning balance expressed in thousands of dollars.
    """
    return get_beginning_unrecognized_tax_benefit_balance(fiscal_year)


@_tool
def get_unrecognized_tax_benefit_movements_tool(fiscal_year: int) -> List[Dict]:
    """Return all individual movement line-items that affected the balance in
    *fiscal_year*.

    Args:
        fiscal_year (int): The fiscal year for which movement detail is needed.

    Returns:
        List[dict]: Each dict contains ``description`` (str) and ``amount`` (int;
        signed, thousands of dollars).
    """
    return get_unrecognized_tax_benefit_movements(fiscal_year)


@_tool
def get_total_unrecognized_tax_benefit_movements_tool(fiscal_year: int) -> int:
    """Return the *net* sum (in thousands of USD) of all movement amounts for
    *fiscal_year*.

    Args:
        fiscal_year (int): The fiscal year whose net movements are requested.

    Returns:
        int: Signed total of all movement amounts (thousands of dollars).
    """
    return get_total_unrecognized_tax_benefit_movements(fiscal_year)


# ---------------------------  Distraction tools  ---------------------------

@_tool
def list_fiscal_years_with_balance_data_tool() -> List[int]:
    """Return every fiscal year for which any year-end balance exists.

    Returns:
        List[int]: Ordered list of fiscal years available in the database.
    """
    return list_fiscal_years_with_balance_data()


@_tool
def get_stock_repurchases_summary_tool(year: int) -> Dict:
    """Return the total shares repurchased and their aggregate cost for *year*.

    This information is unrelated to unrecognised tax benefits and exists only
    as a potential distraction.

    Args:
        year (int): Calendar year to summarise (e.g. ``2007``).

    Returns:
        Dict: ``{"shares": int, "cost_millions": float}``.
    """
    return get_stock_repurchases_summary(year)

###############################################################################
# Helper – build the actual ToolCallingAgent                                 #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools."""

    tool_objects = [
        get_ending_unrecognized_tax_benefit_balance_tool,
        get_beginning_unrecognized_tax_benefit_balance_tool,
        get_unrecognized_tax_benefit_movements_tool,
        get_total_unrecognized_tax_benefit_movements_tool,
        list_fiscal_years_with_balance_data_tool,
        get_stock_repurchases_summary_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# Command-line interface                                                     #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL.")
    args = parser.parse_args()

    # Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()