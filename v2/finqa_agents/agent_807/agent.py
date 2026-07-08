import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – lightweight agent framework                          
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover (installed in evaluation env)
    raise ImportError(
        "The `smolagents` package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific utility functions (from our augmented tool layer)           
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_repurchase_quarters,
    get_quarterly_repurchase_shares_thousand,
    get_quarterly_repurchase_cost_thousand,
    get_summary_repurchase_data,
    get_dividend_per_share,
)

###############################################################################
# Wrap raw Python functions into *smolagents* Tool objects                    #
###############################################################################

@_make_tool
def list_repurchase_quarters_tool(year: int) -> List[str]:
    """Return the fiscal-quarter labels that have repurchase data for *year*.

    Args:
        year: Fiscal year of interest (e.g. 2019).
    Returns:
        A list of quarter strings such as ["Q1", "Q2", ...].
    """
    return list_repurchase_quarters(year)


@_make_tool
def get_quarterly_repurchase_shares_thousand_tool(year: int, quarter: str) -> float:
    """Thousands of shares repurchased in the given *year* and *quarter*.

    Args:
        year: Fiscal year (e.g. 2019).
        quarter: Fiscal quarter label ("Q1", "Q2", etc.).
    Returns:
        Number of shares repurchased expressed in **thousands**.
    """
    return get_quarterly_repurchase_shares_thousand(year, quarter)


@_make_tool
def get_quarterly_repurchase_cost_thousand_tool(year: int, quarter: str) -> float:
    """Thousands of U.S. dollars spent on repurchases in *year*-*quarter*.

    Args:
        year: Fiscal year (e.g. 2019).
        quarter: Fiscal quarter label ("Q1", "Q2", etc.).
    Returns:
        Repurchase cash outlay expressed in **thousands of USD**.
    """
    return get_quarterly_repurchase_cost_thousand(year, quarter)


@_make_tool
def get_summary_repurchase_data_tool(year: int) -> Dict[str, float]:
    """Return summary-level repurchase figures for *year* (shares & cost).

    Args:
        year: Fiscal year (e.g. 2019).
    Returns:
        Dictionary with keys ``shares_million`` and ``cost_million``.  Note that
        these numbers may include rounding errors relative to the quarterly
        ledger.
    """
    return get_summary_repurchase_data(year)


@_make_tool
def get_dividend_per_share_tool(year: int, quarter: str) -> float:
    """Cash dividend per share declared in the specified period.

    Args:
        year: Fiscal year (e.g. 2019).
        quarter: Fiscal quarter label ("Q1", "Q2", etc.).
    Returns:
        Dividend per share in USD.  (This tool is *not* required to solve the
        target question; it exists as a distraction.)
    """
    return get_dividend_per_share(year, quarter)

###############################################################################
# Factory – construct a ToolCallingAgent                                     #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a smolagents.ToolCallingAgent wired to our financial tools.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: Provider API key (if required by the backend).
        api_base: Override for the API base URL (optional).
    Returns:
        Configured ToolCallingAgent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools: List[Tool] = [
        list_repurchase_quarters_tool,
        get_quarterly_repurchase_shares_thousand_tool,
        get_quarterly_repurchase_cost_thousand_tool,
        get_summary_repurchase_data_tool,
        get_dividend_per_share_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=10,  # moderate logging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Invoke the WestRock QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="Model provider API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call transcript",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run --------------------------------------------------
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()