import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# smolagents – lightweight library for tool-calling LLM agents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required.  Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_investment_categories as _list_investment_categories,
    get_average_investment_balance as _get_avg_bal,
    get_period_end_investment_balance as _get_pe_bal,
    compute_ratio_rounded as _compute_ratio,
    get_interest_rate as _get_ir,
    list_derivative_trade_ids as _list_trades,
    get_trade_mtm as _get_mtm,
)

###############################################################################
#  Tool wrappers – exposed to the LLM agent
###############################################################################

@_make_tool
def list_investment_categories() -> List[str]:
    """Return all investment category identifiers.

    Returns:
        List[str]: A list of category strings such as "AFS", "HTM", etc.
    """
    return _list_investment_categories()


@_make_tool
def get_average_investment_balance(year: int, category: str) -> float:
    """Retrieve the *average* balance (in millions) for the given period.

    Args:
        year: Fiscal year of interest (e.g. ``2017``).
        category: Investment category identifier (e.g. ``"AFS"``).

    Returns:
        float: Average balance in millions of USD.
    """
    return _get_avg_bal(year, category)


@_make_tool
def get_period_end_investment_balance(year: int, category: str) -> float:
    """Retrieve the *period-end* balance (in millions) for the given period.

    Args:
        year: Fiscal year of interest.
        category: Investment category identifier.

    Returns:
        float: Period-end balance in millions of USD.
    """
    return _get_pe_bal(year, category)


@_make_tool
def compute_ratio_rounded(numerator: float, denominator: float, decimals: int = 3) -> float:
    """Divide ``numerator`` by ``denominator`` and round the result.

    Args:
        numerator: Value that appears in the numerator of the ratio.
        denominator: Value that appears in the denominator of the ratio.
        decimals: Number of decimal places to round to (default = 3).

    Returns:
        float: The rounded ratio.
    """
    return _compute_ratio(numerator, denominator, decimals)


# ----------------------- Noise / distraction tools --------------------------

@_make_tool
def get_interest_rate(date: str, tenor: str) -> float:
    """Interest-rate lookup function (primarily a distractor).

    Args:
        date: The curve date in ``YYYY-MM-DD`` format.
        tenor: Interest-rate tenor such as ``"5Y"``.

    Returns:
        float: Rate expressed as a percentage.
    """
    return _get_ir(date, tenor)


@_make_tool
def list_derivative_trade_ids(limit: int = 10) -> List[str]:
    """List a sample of derivative trade identifiers.

    Args:
        limit: Maximum number of trade IDs to return (default = 10).

    Returns:
        List[str]: A list containing up to ``limit`` trade IDs.
    """
    return _list_trades(limit)


@_make_tool
def get_trade_mtm(trade_id: str) -> float:
    """Return the mark-to-market value for a derivative trade (noise).

    Args:
        trade_id: Unique identifier of the trade (e.g. ``"IRSWAP_007"``).

    Returns:
        float: MTM value in USD millions.
    """
    return _get_mtm(trade_id)

###############################################################################
#  Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to all tool wrappers.

    Args:
        model_name: Name of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key (or compatible) – may be ``None`` if provided via env-var.
        api_base: Optional custom API base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """
    tools = [
        list_investment_categories,
        get_average_investment_balance,
        get_period_end_investment_balance,
        compute_ratio_rounded,
        get_interest_rate,            # noise
        list_derivative_trade_ids,    # noise
        get_trade_mtm,                # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
#  CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if set via env var)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
