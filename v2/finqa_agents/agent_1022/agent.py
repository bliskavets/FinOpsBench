import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the evaluation environment provides it
    raise ImportError(
        "The 'smolagents' Python package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from the augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_equity_compensation_plans,
    get_plan_requires_additional_approval,
    list_award_types_for_plan,
    get_award_quantity,
    get_remaining_shares_available,
    get_stock_price_on_date,  # distraction tool
    get_approval_history,     # distraction tool
)

###############################################################################
# Wrap the raw Python functions with smolagents' @tool decorator so the LLM   #
# can call them.  Each docstring **must** contain a description of every arg  #
# for JSON-schema generation to succeed.                                      #
###############################################################################

@make_tool
def list_equity_compensation_plans_tool() -> List[str]:
    """Return the names of all equity-compensation plans maintained by the company."""
    return list_equity_compensation_plans()


@make_tool
def get_plan_requires_additional_approval_tool(plan_name: str) -> bool:
    """Tell whether a plan needs extra shareholder approvals for further issuances.

    Args:
        plan_name: The human-readable name of an equity-compensation plan.

    Returns:
        True  – additional approval *is* required.
        False – the plan can continue issuing without further approvals.
    """
    return get_plan_requires_additional_approval(plan_name)


@make_tool
def list_award_types_for_plan_tool(plan_name: str) -> List[str]:
    """List the distinct award types ever granted under a plan.

    Args:
        plan_name: The equity-compensation plan whose award types you want to inspect.

    Returns:
        A list of award-type strings such as ``["share", "unit", "option"]``.
    """
    return list_award_types_for_plan(plan_name)


@make_tool
def get_award_quantity_tool(plan_name: str, fiscal_year: int, award_type: str) -> int:
    """Retrieve how many awards of *award_type* were granted in *fiscal_year* under *plan_name*.

    Args:
        plan_name: Name of the plan.
        fiscal_year: Fiscal year of interest (e.g. 2018).
        award_type: Award category (e.g. "share", "unit", "option").

    Returns:
        Integer quantity of awards granted (0 if none).
    """
    return get_award_quantity(plan_name, fiscal_year, award_type)


@make_tool
def get_remaining_shares_available_tool(plan_name: str, as_of_date: str) -> int:
    """Return shares still available for issuance under a plan on a given date.

    Args:
        plan_name: Name of the equity-compensation plan.
        as_of_date: Snapshot date in ``YYYY-MM-DD`` format.

    Returns:
        Number of shares that may yet be issued under the plan on *as_of_date*.
    """
    return get_remaining_shares_available(plan_name, as_of_date)


# ---- Distraction / supplementary tools ------------------------------------

@make_tool
def get_stock_price_on_date_tool(trade_date: str) -> float:
    """Return the company’s closing stock price on *trade_date*.

    Args:
        trade_date: Calendar date in ``YYYY-MM-DD`` format.

    Returns:
        Closing price in USD.
    """
    return get_stock_price_on_date(trade_date)


@make_tool
def get_approval_history_tool(plan_name: str) -> List[Dict[str, Any]]:
    """Return the shareholder-approval history for *plan_name* (noise tool).

    Args:
        plan_name: Equity-compensation plan whose approval history is requested.

    Returns:
        List of dicts with keys ``approval_date`` and ``shares_approved``.
    """
    return get_approval_history(plan_name)


###############################################################################
# Helper: build the agent                                                    #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools."""

    tool_objs = [
        list_equity_compensation_plans_tool,
        get_plan_requires_additional_approval_tool,
        list_award_types_for_plan_tool,
        get_award_quantity_tool,
        get_remaining_shares_available_tool,
        # Supplemental / noise tools
        get_stock_price_on_date_tool,
        get_approval_history_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        model=model,
        tools=tool_objs,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,  # include reasoning & tool calls in verbose output
    )
    return agent


###############################################################################
# Main CLI entry-point                                                       #
###############################################################################

def main() -> None:
    """Run the LLM agent with the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's full reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
