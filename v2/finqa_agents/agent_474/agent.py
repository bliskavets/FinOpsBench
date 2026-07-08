import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# third-party dependency: smolagents                                           
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required for this script to run. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)                       
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after the smolagents check
    list_all_companies,
    get_fiscal_years_for_company,
    get_period_end_date,
    get_cash_flow_amount,
    get_absolute_cash_flow_amount,
    compute_percentage,
    get_total_cash_flow_for_year,
    get_cash_flow_sign,
)

###############################################################################
# TOOL WRAPPERS (exposed to the language model)                               #
###############################################################################
# NOTE ─ smolagents inspects function *signatures* **and** *doc-strings* in  
# order to derive the JSON schema used for tool calls.  Every argument must   
# therefore be documented in an ``Args:`` section, otherwise a                
# DocstringParsingException will be raised at runtime.                        
###############################################################################


@_tool
def list_all_companies_tool() -> List[Dict[str, str]]:
    """Return every company's *ticker* and legal *name* contained in the dataset.

    Returns:
        A list where each element is a dict with keys ``ticker`` and ``name``.
    """
    return list_all_companies()


@_tool
def get_fiscal_years_for_company_tool(ticker: str) -> List[int]:
    """List fiscal years available for a given company.

    Args:
        ticker: The company's ticker symbol (e.g. ``"TCO"``).

    Returns:
        An ordered list of integer years (e.g. ``[2015, 2016, 2017]``).
    """
    return get_fiscal_years_for_company(ticker)


@_tool
def get_period_end_date_tool(ticker: str, year: int) -> str:
    """Get the ISO date string that marks the end of a company's fiscal year.

    Args:
        ticker: The company's ticker symbol.
        year:   Fiscal year of interest (calendar year, e.g. ``2017``).

    Returns:
        ISO-formatted date string, e.g. ``"2017-12-31"``.
    """
    return get_period_end_date(ticker, year)


@_tool
def get_cash_flow_amount_tool(ticker: str, year: int, category: str) -> float:
    """Retrieve the *signed* cash-flow amount for a given category.

    Args:
        ticker:   Company ticker symbol.
        year:     Fiscal year (integer).
        category: One of ``"operating"``, ``"investing"`` or ``"financing"``.

    Returns:
        Cash-flow figure in *millions* USD (positive = inflow, negative = outflow).
    """
    return get_cash_flow_amount(ticker, year, category)  # type: ignore[arg-type]


@_tool
def get_absolute_cash_flow_amount_tool(ticker: str, year: int, category: str) -> float:
    """Retrieve the *absolute* (non-negative) value of the specified cash-flow.

    Args:
        ticker:   Company ticker symbol.
        year:     Fiscal year.
        category: Cash-flow category (``"operating"``, ``"investing"`` or ``"financing"``).

    Returns:
        Magnitude of the cash-flow in millions USD (always ≥ 0).
    """
    return get_absolute_cash_flow_amount(ticker, year, category)  # type: ignore[arg-type]


@_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute a formatted percentage string.

    Args:
        numerator:   Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        decimals:    Number of decimal places in the output (default ``1``).

    Returns:
        Percentage as a string, e.g. ``"71.3%"``.
    """
    return compute_percentage(numerator, denominator, decimals)


@_tool
def get_total_cash_flow_for_year_tool(ticker: str, year: int) -> float:
    """Sum the three primary cash-flow categories for a company/year.

    Args:
        ticker: Company ticker.
        year:   Fiscal year.

    Returns:
        Combined cash-flow (operating + investing + financing) in millions USD.
    """
    return get_total_cash_flow_for_year(ticker, year)


@_tool
def get_cash_flow_sign_tool(ticker: str, year: int, category: str) -> str:
    """Return a text label describing the sign of a cash-flow amount.

    Args:
        ticker:   Company ticker.
        year:     Fiscal year.
        category: Cash-flow category.

    Returns:
        One of ``"positive"``, ``"negative"`` or ``"zero"``.
    """
    return get_cash_flow_sign(ticker, year, category)

###############################################################################
# Agent factory                                                               #
###############################################################################

def _build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent already wired to every finance helper."""

    registry = [
        list_all_companies_tool,
        get_fiscal_years_for_company_tool,
        get_period_end_date_tool,
        get_cash_flow_amount_tool,
        get_absolute_cash_flow_amount_tool,
        compute_percentage_tool,
        get_total_cash_flow_for_year_tool,
        get_cash_flow_sign_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=registry,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# JSON serialisation helpers                                                  #
###############################################################################

def _jsonable(obj: Any) -> Any:  # pragma: no cover – utility
    """Recursively convert *obj* into types supported by ``json.dumps``."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, list):
        return [_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    # Fallback: use ``str`` representation
    return str(obj)


def _result_to_payload(result) -> Dict[str, Any]:  # pragma: no cover
    """Convert the *smolagents* Result object into a JSON-serialisable dict."""
    return {
        "output": result.output,
        "messages": _jsonable(getattr(result, "messages", [])),
        "steps": _jsonable(getattr(result, "steps", [])),
    }

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood OK in scripts
    """Run the LLM agent and persist both the final answer & verbose trace."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning trace & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    json_payload = json.dumps(_result_to_payload(result), indent=2)
    Path(args.output_verbose).write_text(json_payload, encoding="utf-8")


if __name__ == "__main__":
    main()
