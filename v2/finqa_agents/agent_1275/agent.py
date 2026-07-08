import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents – lightweight framework for tool-calling
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment provides it
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_total_debt_repurchase_cost,
    list_all_cost_components,
    list_components_for_fiscal_year,
    get_component_amount,
    get_breakdown_for_fiscal_year,
    get_share_repurchase_cash_spent,
    get_debt_maturity_amount,
)

###############################################################################
# Tool wrappers – each must have a precise docstring so that smolagents is
# able to build a JSON schema automatically.  Only the functions relevant to
# solving the task plus a couple of distractions are exposed.
###############################################################################

@make_tool
def get_total_debt_repurchase_cost_tool(fiscal_year: int) -> float:  # noqa: D401
    """Return the *aggregate* debt-repurchase cost booked in a fiscal year.

    Args:
        fiscal_year (int): Fiscal year of interest (e.g., ``2005``).

    Returns:
        float: Total debt-repurchase cost for *fiscal_year* (millions USD).
    """

    return get_total_debt_repurchase_cost(fiscal_year)


@make_tool
def list_all_cost_components_tool() -> List[str]:  # noqa: D401
    """List every cost-component name tracked by the finance system.

    Returns:
        List[str]: Alphabetically-sorted list of cost-component names.
    """

    return list_all_cost_components()


@make_tool
def list_components_for_fiscal_year_tool(fiscal_year: int) -> List[str]:  # noqa: D401
    """Return component names that have non-zero amounts in a fiscal year.

    Args:
        fiscal_year (int): Fiscal year to inspect.

    Returns:
        List[str]: Alphabetically-sorted component names.
    """

    return list_components_for_fiscal_year(fiscal_year)


@make_tool
def get_component_amount_tool(fiscal_year: int, component_name: str) -> float:  # noqa: D401
    """Return the amount booked for *component_name* in *fiscal_year*.

    Args:
        fiscal_year (int): Fiscal year (e.g., ``2005``).
        component_name (str): Exact component name, case-insensitive.

    Returns:
        float: Amount in millions of USD.
    """

    return get_component_amount(fiscal_year, component_name)


@make_tool
def get_breakdown_for_fiscal_year_tool(
    fiscal_year: int,
) -> List[Tuple[str, float]]:  # noqa: D401
    """Return the full (component, amount) breakdown for a fiscal year.

    Args:
        fiscal_year (int): Fiscal year of interest.

    Returns:
        List[Tuple[str, float]]: Tuples of (component_name, amount_mn).
    """

    return get_breakdown_for_fiscal_year(fiscal_year)

# ---------------------------------------------------------------------------
# Decoy tools – not necessary to answer the question but increase search space
# ---------------------------------------------------------------------------

@make_tool
def get_share_repurchase_cash_spent_tool(fiscal_year: int) -> float:  # noqa: D401
    """Return the cash spent on share buy-backs in a fiscal year (decoy).

    Args:
        fiscal_year (int): Fiscal year to query.

    Returns:
        float: Cash spent (millions USD).
    """

    return get_share_repurchase_cash_spent(fiscal_year)


@make_tool
def get_debt_maturity_amount_tool(fiscal_year: int, maturity_type: str) -> float:  # noqa: D401
    """Return the amount of a specific debt maturity coming due (decoy).

    Args:
        fiscal_year (int): Fiscal year of interest.
        maturity_type (str): Description of the maturity category.

    Returns:
        float: Amount in millions of USD.
    """

    return get_debt_maturity_amount(fiscal_year, maturity_type)

###############################################################################
# Agent constructor                                                           #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent."""

    tools = [
        get_total_debt_repurchase_cost_tool,
        list_all_cost_components_tool,
        list_components_for_fiscal_year_tool,
        get_component_amount_tool,
        get_breakdown_for_fiscal_year_tool,
        get_share_repurchase_cash_spent_tool,  # decoy
        get_debt_maturity_amount_tool,         # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tools,
        max_steps=12,        # optimal plan uses ~3
        verbosity_level=20,  # capture reasoning for debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool assistance.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the full reasoning trace and tool calls.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL.")
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)  # ToolAgentResult from smolagents

    # 3️⃣  Persist outputs -----------------------------------------------------
    # Plain answer
    Path(args.output).write_text(str(getattr(run_result, "output", "")).strip())

    # Verbose trace JSON – convert non-serialisable objects to strings
    steps_serialised = None
    if hasattr(run_result, "steps") and run_result.steps is not None:
        steps_serialised = [str(step) for step in run_result.steps]

    messages_serialised = None
    if hasattr(run_result, "messages") and run_result.messages is not None:
        messages_serialised = [str(msg) for msg in run_result.messages]

    verbose_payload = {
        "output": str(getattr(run_result, "output", None)),
        "steps": steps_serialised,
        "messages": messages_serialised,
        "raw": str(run_result),
    }

    with Path(args.output_verbose).open("w") as fh:
        json.dump(verbose_payload, fh, indent=2)


if __name__ == "__main__":
    main()
