import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented *tools* layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_symbols,
    get_company_name,
    get_available_years_for_company,
    get_average_repurchase_price,
    compute_percentage_change,
    list_quarterly_dividends,
    get_year_with_highest_avg_price,
)

###############################################################################
#                         🔧  Tool wrappers for the LLM  🔧                   #
###############################################################################

@_make_tool
def list_all_company_symbols_tool() -> List[str]:
    """Return every ticker symbol stored in the synthetic database."""

    return list_all_company_symbols()


@_make_tool
def get_company_name_tool(symbol: str) -> str:
    """Return the full, human-readable company name.

    Args:
        symbol: Stock-market ticker (e.g. "SLB").

    Returns:
        The legal company name (e.g. "Schlumberger Limited").
    """

    return get_company_name(symbol)


@_make_tool
def get_available_years_for_company_tool(symbol: str) -> List[int]:
    """List calendar years that have share-repurchase data for *symbol*.

    Args:
        symbol: Company ticker.

    Returns:
        A sorted list of years, e.g. ``[2007, 2008, 2009]``.
    """

    return get_available_years_for_company(symbol)


@_make_tool
def get_average_repurchase_price_tool(symbol: str, year: int) -> float:
    """Average price paid per share (USD) for *symbol* in *year*.

    Args:
        symbol: Company ticker.
        year:   Calendar year of interest.

    Returns:
        Average repurchase price expressed in U.S. dollars.
    """

    return get_average_repurchase_price(symbol, year)


@_make_tool
def compute_percentage_change_tool(start_price: float, end_price: float) -> int:
    """Compute integer % change from *start_price* to *end_price*.

    Args:
        start_price: Older price (baseline).
        end_price:   Newer price.

    Returns:
        The rounded percent change.  A negative value indicates a decrease.
    """

    return compute_percentage_change(start_price, end_price)

###############################################################################
#  Supplementary / distracting wrappers – NOT required for optimal solution  #
###############################################################################

@_make_tool
def list_quarterly_dividends_tool(symbol: str, year: int) -> List[float]:
    """Return the four quarterly dividend amounts (decoy information).

    Args:
        symbol: Company ticker.
        year:   Fiscal year.

    Returns:
        A list with four dividend-per-share values.
    """

    return list_quarterly_dividends(symbol, year)


@_make_tool
def get_year_with_highest_avg_price_tool(symbol: str) -> Tuple[int, float]:
    """Year with the highest average repurchase price (decoy information).

    Args:
        symbol: Company ticker.

    Returns:
        A tuple ``(year, price)`` where *price* is the maximum average
        repurchase price for the company.
    """

    return get_year_with_highest_avg_price(symbol)


# ---------------------------------------------------------------------------
#                     🏗️  Build a Tool-Calling Agent instance                
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ``ToolCallingAgent`` wired to our tools."""

    toolset = [
        list_all_company_symbols_tool,
        get_company_name_tool,
        get_available_years_for_company_tool,
        get_average_repurchase_price_tool,
        compute_percentage_change_tool,
        # --- extras (potential distractions) ---
        list_quarterly_dividends_tool,
        get_year_with_highest_avg_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#                                CLI entry-point                             
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialize messages in a best-effort manner (fall back to str if to_dict absent)
    serialized_messages = []
    for msg in run_result.messages:
        if hasattr(msg, "to_dict"):
            try:
                serialized_messages.append(msg.to_dict())
            except Exception:  # pragma: no cover
                serialized_messages.append(str(msg))
        else:
            serialized_messages.append(str(msg))

    verbose_payload = {
        "output": final_answer,
        "messages": serialized_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()