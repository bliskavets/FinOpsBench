import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents dependencies ----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from our augmented toolkit ---------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_cash_flow_item_names,
    get_cash_flow_amount,
    calculate_percentage_change,
    format_percentage,
    get_random_cash_flow_amount,  # distractor
)

###############################################################################
#                              Tool wrappers                                  #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of fiscal years that have any cash-flow data."""

    return list_available_years()


@_make_tool
def list_cash_flow_item_names_tool() -> List[str]:
    """Return all cash-flow line-item names present in the database."""

    return list_cash_flow_item_names()


@_make_tool
def get_cash_flow_amount_tool(year: int, item_name: str) -> int:
    """Retrieve a specific cash-flow amount.

    Args:
        year: Fiscal year for which the amount is requested (e.g. ``2011``).
        item_name: Exact cash-flow line-item name (e.g. "net cash provided by operating activities").

    Returns:
        The amount (in millions of USD) corresponding to *item_name* in *year*.
    """

    return get_cash_flow_amount(year, item_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float, decimals: int = 2) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: Comparative value.
        decimals: Number of decimal places to round the result to.

    Returns:
        Percentage change rounded to *decimals* places.
    """

    return calculate_percentage_change(old_value, new_value, decimals)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric percentage so that it contains an explicit sign and a trailing % symbol.

    Args:
        value: Numeric percentage (e.g. ``-10`` or ``5.5``).

    Returns:
        Human-readable percentage string (e.g. "-10%" or "+5.5%").
    """

    return format_percentage(value)


###############################################################################
#   Distractor tool – included intentionally (not required for optimal plan) #
###############################################################################


@_make_tool
def get_random_cash_flow_amount_tool(year: int) -> int:
    """Return a random cash-flow amount for the chosen year (distractor).

    Args:
        year: Fiscal year to sample from.

    Returns:
        A randomly selected cash-flow figure (millions USD).
    """

    return get_random_cash_flow_amount(year)


###############################################################################
#                               Agent builder                                 #
###############################################################################


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 10,
) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to the tools above."""

    toolset: List[Tool] = [
        list_available_years_tool,
        list_cash_flow_item_names_tool,
        get_cash_flow_amount_tool,
        calculate_percentage_change_tool,
        format_percentage_tool,
        get_random_cash_flow_amount_tool,  # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=max_steps,
        return_full_result=True,
    )
    return agent


###############################################################################
#                               CLI runner                                    #
###############################################################################


def main() -> None:
    """Execute the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to store the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed run information")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider (if custom)")
    parser.add_argument("--max_steps", type=int, default=10, help="Maximum number of tool-calling steps")
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent -------------------------------------------
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
        max_steps=args.max_steps,
    )

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist the plain answer ------------------------------------------
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose details for debugging -----------------------------
    verbose_dict = {
        "output": result.output,
        "messages": getattr(result, "messages", None),
        "tool_calls": getattr(result, "tool_calls", None),
        "steps": getattr(result, "steps", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_dict, indent=2, default=str))


if __name__ == "__main__":
    main()
