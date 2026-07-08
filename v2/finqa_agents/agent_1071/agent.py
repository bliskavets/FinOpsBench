import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents imports (agent framework + OpenAI backend model)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation env must provide smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementations imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_tickers,
    get_company_full_name,
    list_metric_categories,
    list_metrics_for_company_year,
    get_metric_amount,
    get_total_long_term_debt,
    get_current_maturities_long_term_debt,
    get_total_outstanding_bond_principal,
)

###############################################################################
# Wrapper helpers – expose every underlying Python function as a *tool* so   #
# that the LLM can call it.  Each docstring **must** list *all* arguments    #
# (smolagents parses them to build the JSON schema).                         #
###############################################################################

@_tool
def list_company_tickers_tool() -> List[str]:
    """Return the list of every ticker symbol available in the database."""

    return list_company_tickers()


@_tool
def get_company_full_name_tool(ticker: str) -> Optional[str]:
    """Return the company’s full legal name for a given ticker.

    Args:
        ticker: The stock–style symbol identifying the company (case-insensitive).

    Returns:
        The full legal name if the ticker exists, otherwise ``None``.
    """

    return get_company_full_name(ticker)


@_tool
def list_metric_categories_tool() -> List[str]:
    """Return all financial metric *category codes* stored in the database."""

    return list_metric_categories()


@_tool
def list_metrics_for_company_year_tool(company_ticker: str, fiscal_year: int) -> Dict[str, float]:
    """List every metric (category → amount) for the specified company and year.

    Args:
        company_ticker: Company ticker symbol (e.g., "KMP").
        fiscal_year:    Fiscal year of interest (e.g., 2013).

    Returns:
        A mapping from category code to amount (in millions).  If no data is
        available, an empty dict is returned.
    """

    return list_metrics_for_company_year(company_ticker, fiscal_year)


@_tool
def get_metric_amount_tool(company_ticker: str, category_code: str, fiscal_year: int) -> Optional[float]:
    """Fetch a single metric for a company and fiscal year.

    Args:
        company_ticker: Company ticker symbol (e.g., "KMP").
        category_code:  The metric category code (e.g., "TOTAL_LONG_TERM_DEBT").
        fiscal_year:    Fiscal year (e.g., 2013).

    Returns:
        The amount (in millions) if found, otherwise ``None``.
    """

    return get_metric_amount(company_ticker, category_code, fiscal_year)


@_tool
def get_total_long_term_debt_tool(company_ticker: str, fiscal_year: int) -> Optional[float]:
    """Convenience wrapper for the *TOTAL_LONG_TERM_DEBT* metric.

    Args:
        company_ticker: Company ticker symbol.
        fiscal_year:    Fiscal year.

    Returns:
        Total long-term debt (in millions) if present, otherwise ``None``.
    """

    return get_total_long_term_debt(company_ticker, fiscal_year)


@_tool
def get_current_maturities_long_term_debt_tool(company_ticker: str, fiscal_year: int) -> Optional[float]:
    """Convenience wrapper for the *CURRENT_MATURITIES_LTD* metric.

    Args:
        company_ticker: Company ticker symbol.
        fiscal_year:    Fiscal year.

    Returns:
        Current maturities of long-term debt (in millions) if present, else ``None``.
    """

    return get_current_maturities_long_term_debt(company_ticker, fiscal_year)


@_tool
def get_total_outstanding_bond_principal_tool(company_ticker: str) -> float:
    """Return the sum of principal for **all** individual bond issues of a company.

    Args:
        company_ticker: Company ticker symbol.

    Returns:
        Aggregate principal outstanding across every bond issue (in millions).
    """

    return get_total_outstanding_bond_principal(company_ticker)

###############################################################################
# Construct the ToolCallingAgent                                             #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Build and return a *smolagents* ToolCallingAgent wired to every tool."""

    tools = [
        list_company_tickers_tool,
        get_company_full_name_tool,
        list_metric_categories_tool,
        list_metrics_for_company_year_tool,
        get_metric_amount_tool,
        get_total_long_term_debt_tool,
        get_current_maturities_long_term_debt_tool,
        get_total_outstanding_bond_principal_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,          # Task is solvable in <5 tool calls; 10 is a safe cap
        verbosity_level=20,    # Include reasoning chain in verbose log
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI-compatible endpoint")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (if not OpenAI)")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace & answer")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist plain answer and verbose trace
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_json() if hasattr(m, "to_json") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
