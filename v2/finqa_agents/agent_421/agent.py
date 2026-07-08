import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency : smolagents                                           
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – `smolagents` provided in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolset        
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_annual_interest,
    get_annual_interest,
    list_quarters_for_year,
    get_quarterly_interest,
    get_financial_statement_item,
    list_debt_issuances,
)

################################################################################
#  Tool wrappers that will be exposed to the LLM agent                         #
################################################################################

@_make_tool
def list_years_with_annual_interest_tool() -> List[int]:
    """Return all fiscal years that have a recorded ANNUAL interest-payment figure.

    Returns:
        List[int]: Sorted list of years available in the table
        ``interest_payments_yearly``.
    """
    return list_years_with_annual_interest()


@_make_tool
def get_annual_interest_tool(year: int) -> Optional[float]:
    """Fetch the annual interest payments (in millions USD) for *year*.

    Args:
        year (int): Fiscal year whose interest-payment amount you need.

    Returns:
        float | None: Amount (millions USD) or ``None`` if *year* is missing
        from the annual table.
    """
    return get_annual_interest(year)


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """List the quarters that contain interest-payment data for *year*.

    Args:
        year (int): Fiscal year of interest (e.g., 2010).

    Returns:
        List[int]: Quarters (1–4) for which records exist.
    """
    return list_quarters_for_year(year)


@_make_tool
def get_quarterly_interest_tool(year: int, quarter: int) -> Optional[float]:
    """Retrieve the interest paid in a specific quarter.

    Args:
        year (int): Fiscal year, such as 2010.
        quarter (int): Quarter number (1, 2, 3, or 4).

    Returns:
        float | None: Interest paid (millions USD) for the quarter, or ``None``
        when the (year, quarter) pair is absent.
    """
    return get_quarterly_interest(year, quarter)


# ---------------------------------------------------------------------------
#  Distractor tools – *not* required for the optimal reasoning path           
# ---------------------------------------------------------------------------

@_make_tool
def get_financial_statement_item_tool(year: int, item_name: str) -> Optional[float]:
    """Retrieve an arbitrary financial-statement metric (mostly distraction).

    Args:
        year (int): Fiscal year.
        item_name (str): Metric to fetch (e.g., "revenue").

    Returns:
        float | None: Value (millions USD) or ``None`` if the combination is
        not present.
    """
    return get_financial_statement_item(year, item_name)


@_make_tool
def list_debt_issuances_tool(min_amount: float = 0.0, max_amount: float = 10_000.0) -> List[Dict[str, Any]]:
    """List debt issuances whose notional size lies within the range.

    Args:
        min_amount (float, optional): Minimum notional amount in millions USD
            (inclusive). Defaults to 0.0.
        max_amount (float, optional): Maximum notional amount in millions USD
            (inclusive). Defaults to 10_000.0.

    Returns:
        List[dict]: Each dict contains ``id``, ``issue_date``, ``amount_million``,
        ``coupon_percent``, and ``maturity_year`` keys.
    """
    return list_debt_issuances(min_amount, max_amount)

################################################################################
#  Helper: build the ToolCallingAgent                                         #
################################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Chat-model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key (str | None): API key for the provider.
        api_base (str | None): Custom API base URL, if required.

    Returns:
        ToolCallingAgent: Configured agent with access to the declared tools.
    """

    tools = [
        list_years_with_annual_interest_tool,
        get_annual_interest_tool,
        list_quarters_for_year_tool,
        get_quarterly_interest_tool,
        get_financial_statement_item_tool,
        list_debt_issuances_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,   # include reasoning in verbose output
        return_full_result=True,
    )
    return agent

################################################################################
#  CLI entry point                                                            #
################################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and record outputs."""

    parser = argparse.ArgumentParser(description="Run the LLM agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent’s final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
