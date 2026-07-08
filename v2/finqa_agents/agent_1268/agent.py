import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by eval infra
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_investments,
    filter_investments,
    get_investment_attributes,
    list_fiscal_years_for_investment,
    get_closing_amount,
    sum_amounts,
    compute_difference,
    get_annual_impairment_charge,
)

# ---------------------------------------------------------------------------
# Wrap each helper into a smolagents Tool
# ---------------------------------------------------------------------------

@_make_tool
def list_all_investments_tool() -> List[int]:
    """Return every *investment_id* present in the synthetic finance DB.

    Returns:
        A list of integer *investment_id* values sorted in ascending order.
    """
    return list_all_investments()


@_make_tool
def filter_investments_tool(
    liquidity: Optional[str] = None,
    accounting_method: Optional[str] = None,
) -> List[int]:
    """Filter investments by their liquidity and/or accounting method.

    Args:
        liquidity: Desired liquidity classification (e.g. ``"non_publicly_traded"``). ``None`` acts as a wildcard.
        accounting_method: Desired accounting method (e.g. ``"cost"``). ``None`` acts as a wildcard.

    Returns:
        A list of *investment_id* values that satisfy **all** provided criteria.
    """
    return filter_investments(liquidity=liquidity, accounting_method=accounting_method)


@_make_tool
def get_investment_attributes_tool(investment_id: int) -> tuple[str, str]:
    """Get the attribute tuple for a specific investment.

    Args:
        investment_id: The unique identifier of the investment.

    Returns:
        A tuple ``(security_liquidity, accounting_method)``.
    """
    return get_investment_attributes(investment_id)


@_make_tool
def list_fiscal_years_for_investment_tool(investment_id: int) -> List[int]:
    """List fiscal years for which closing amounts are stored.

    Args:
        investment_id: The investment whose years should be listed.

    Returns:
        A sorted list of fiscal year integers.
    """
    return list_fiscal_years_for_investment(investment_id)


@_make_tool
def get_closing_amount_tool(investment_id: int, fiscal_year: int) -> int:
    """Return the closing amount (in thousands USD) for a given investment & year.

    Args:
        investment_id: The investment identifier.
        fiscal_year:  Fiscal year of interest (e.g., 2009).

    Returns:
        The closing amount expressed in *thousands* of USD.
    """
    return get_closing_amount(investment_id, fiscal_year)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Add together a list of integers.

    Args:
        amounts: A list of numeric amounts (integers).

    Returns:
        The arithmetic sum of *amounts*.
    """
    return sum_amounts(amounts)


@_make_tool
def compute_difference_tool(newer_amount: int, older_amount: int) -> int:
    """Compute ``newer_amount − older_amount``.

    Args:
        newer_amount: The more recent value.
        older_amount: The earlier value to subtract from *newer_amount*.

    Returns:
        The signed difference (can be negative).
    """
    return compute_difference(newer_amount, older_amount)


# Distractor tool ----------------------------------------------------------------

@_make_tool
def get_annual_impairment_charge_tool(investment_id: int, fiscal_year: int) -> int:
    """Return the annual impairment charge for an investment & year.

    Args:
        investment_id: The investment identifier.
        fiscal_year:  Fiscal year of interest.

    Returns:
        The impairment charge (in thousands USD) or 0 if none recorded.
    """
    return get_annual_impairment_charge(investment_id, fiscal_year)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up to all domain tools."""

    tool_objects = [
        list_all_investments_tool,
        filter_investments_tool,
        get_investment_attributes_tool,
        list_fiscal_years_for_investment_tool,
        get_closing_amount_tool,
        sum_amounts_tool,
        compute_difference_tool,
        get_annual_impairment_charge_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the equity-investment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="File to write the full reasoning & tool-call trace (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)  # smolagents.RunResult

    # 3️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip())

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
