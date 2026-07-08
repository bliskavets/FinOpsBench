import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency that provides the LLM/tool framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval container
    raise ImportError(
        "The 'smolagents' package is required. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset                    
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_funded_years,
    list_unfunded_years,
    list_misc_flow_types,
    get_funded_contribution,
    get_unfunded_payment,
    get_misc_cash_flow,
    add,
    percentage_increase,
)

###############################################################################
# 🛠️  Wrap every domain function in a smolagents ``Tool`` with rich docstrings
###############################################################################

@_make_tool
def list_funded_years_tool() -> List[int]:
    """Return all calendar years for which the database stores cash
    contributions to *funded* pension plans.

    Returns:
        List[int]: Sorted list of years (e.g., ``[2011, 2012, 2013]``).
    """
    return list_funded_years()


@_make_tool
def list_unfunded_years_tool() -> List[int]:
    """Return all calendar years for which the database stores benefit
    payments for *unfunded* pension plans.

    Returns:
        List[int]: Sorted list of years.
    """
    return list_unfunded_years()


@_make_tool
def list_misc_flow_types_tool() -> List[str]:
    """Return the distinct cash-flow categories present in an unrelated table.

    This information is generally a distraction for the current question, but
    it may be useful in other analyses.

    Returns:
        List[str]: Alphabetically sorted list of flow-type strings.
    """
    return list_misc_flow_types()


@_make_tool
def get_funded_contribution_tool(year: int) -> float:
    """Return the cash contributions to *funded* pension plans for a given
    year.

    Args:
        year: Fiscal/calendar year for which the contribution figure is
            requested (e.g., ``2013``).

    Returns:
        float: Contribution amount expressed in USD **millions**.
    """
    return get_funded_contribution(year)


@_make_tool
def get_unfunded_payment_tool(year: int) -> float:
    """Return the benefit payments for *unfunded* pension plans for a given
    year.

    Args:
        year: Fiscal/calendar year (e.g., ``2012``).

    Returns:
        float: Payment amount expressed in USD **millions**.
    """
    return get_unfunded_payment(year)


@_make_tool
def get_misc_cash_flow_tool(year: int, flow_type: str) -> float:
    """Return an amount from the decoy *misc_cash_flows* table.

    Args:
        year: Fiscal/calendar year.
        flow_type: Category of cash flow (e.g., ``"capital_expenditures"``).

    Returns:
        float: Amount expressed in USD millions.
    """
    return get_misc_cash_flow(year, flow_type)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        float: ``a + b``
    """
    return add(a, b)


@_make_tool
def percentage_increase_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage increase from *old_value* to *new_value*.

    Args:
        new_value: The more recent figure.
        old_value: The baseline (earlier) figure.

    Returns:
        float: Percentage increase rounded to two decimal places (e.g., ``12.34``).
    """
    return percentage_increase(new_value, old_value)

###############################################################################
# 🧠  Agent factory                                                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* wired to all available tools."""

    tools = [
        list_funded_years_tool,
        list_unfunded_years_tool,
        list_misc_flow_types_tool,
        get_funded_contribution_tool,
        get_unfunded_payment_tool,
        get_misc_cash_flow_tool,
        add_tool,
        percentage_increase_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
# 🚀  CLI entry-point                                                         #
###############################################################################

def main() -> None:
    """Run the LLM-powered agent and persist both the answer and the trace."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    trace_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
            for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2))


if __name__ == "__main__":
    main()
