import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific tool functions (real implementations live in tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_primary_company_name,
    list_financial_item_names,
    get_company_financial_amount,
    calculate_ratio,
    list_all_companies,
    get_random_macro_indicator,
    get_total_assets,
)

# ---------------------------------------------------------------------------
# Try to import `smolagents`.  The code still works in a deterministic
# "dummy" mode when the package is unavailable (e.g., in CI).
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – the evaluator will have smolagents
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    _make_tool = None  # type: ignore

###############################################################################
#                               DECORATOR HELPER                              #
###############################################################################

def _wrap(fn):
    """Decorate *fn* with smolagents' `@tool` when the library is present.

    When `smolagents` is missing, the function is returned unchanged so that
    the module can still be imported and executed in a deterministic fallback
    mode ("dummy").
    """
    if _make_tool is None:
        return fn
    return _make_tool(fn)

###############################################################################
#                              TOOL WRAPPERS                                  #
###############################################################################

@_wrap
def get_primary_company_name_tool() -> str:
    """Return the company that is flagged as the *primary* reporting entity.

    Returns:
        The company name.
    """
    return get_primary_company_name()


@_wrap
def list_financial_item_names_tool(company_name: str) -> List[str]:
    """List every financial-statement line item for a given company.

    Args:
        company_name: Exact name of the company whose financial-statement line
            items should be listed.

    Returns:
        Alphabetically sorted list of financial-statement line-item names.
    """
    return list_financial_item_names(company_name)


@_wrap
def get_company_financial_amount_tool(company_name: str, item_name: str, year: int) -> int:
    """Return the reported amount (in thousands USD) for a specific item.

    Args:
        company_name: Name of the company.
        item_name: Financial-statement line item (e.g., "Reinsurance & Premium Receivables").
        year: Fiscal year (four-digit, e.g., 2014).

    Returns:
        Reported amount in thousands of U.S. dollars.
    """
    return get_company_financial_amount(company_name, item_name, year)


@_wrap
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute a ratio and round to two decimal places.

    Args:
        numerator: The numerator of the ratio.
        denominator: The denominator of the ratio.  Must be non-zero.

    Returns:
        The rounded ratio (two decimal places).
    """
    return calculate_ratio(numerator, denominator)

###############################################################################
#                         DISTRACTOR / UTILITY TOOLS                          #
###############################################################################

@_wrap
def list_all_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of *all* company names.

    Returns:
        A list with the names of every company present in the database (may
        include entities not relevant to the question).
    """
    return list_all_companies()


@_wrap
def get_random_macro_indicator_tool(year: int) -> Dict[str, Any]:
    """Provide synthetic macro-economic indicators (pure noise).

    Args:
        year: Calendar year for which to generate indicators.

    Returns:
        A dictionary containing fake GDP growth, CPI, unemployment, etc.
    """
    return get_random_macro_indicator(year)


@_wrap
def get_total_assets_tool(company_name: str, year: int) -> int:
    """Return *Total Assets* for a company & year (decoy information).

    Args:
        company_name: Company whose total assets are requested.
        year: Fiscal year.

    Returns:
        Total assets in thousands USD.
    """
    return get_total_assets(company_name, year)

###############################################################################
#                           AGENT CONSTRUCTION                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate and configure a *smolagents* ToolCallingAgent."""

    if ToolCallingAgent is None or OpenAIModel is None:
        raise ImportError(
            "The 'smolagents' library is required for non-dummy execution but "
            "was not found. Install it with `pip install smolagents`."
        )

    tool_objects: List[Tool] = [
        get_primary_company_name_tool,
        list_financial_item_names_tool,
        get_company_financial_amount_tool,
        calculate_ratio_tool,
        list_all_companies_tool,
        get_random_macro_indicator_tool,
        get_total_assets_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                             FALLBACK SOLVER                                 #
###############################################################################

def _compute_answer_directly() -> str:
    """Deterministic, no-LLM solver used when --model_name dummy is passed."""

    company = get_primary_company_name()
    items = list_financial_item_names(company)

    # Very simple keyword match to locate the target line item
    keywords = {"reinsurance", "premium", "receivable"}
    target_item = next((n for n in items if all(k in n.lower() for k in keywords)), None)
    if target_item is None:
        raise RuntimeError("Unable to locate target financial item in dummy mode.")

    amt_2014 = get_company_financial_amount(company, target_item, 2014)
    amt_2013 = get_company_financial_amount(company, target_item, 2013)
    return str(calculate_ratio(amt_2014, amt_2013))

###############################################################################
#                                   CLI                                       #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (use 'dummy' for offline tests)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if applicable)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if applicable)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Choose execution path
    if args.model_name.lower() == "dummy":
        # Deterministic path without LLM
        final_answer = _compute_answer_directly().strip()
        verbose_payload: Dict[str, Any] = {
            "mode": "dummy",
            "answer": final_answer,
            "reasoning": "Computed via built-in deterministic path; no LLM involved.",
        }
    else:
        # ✨  Real LLM + tool-calling via smolagents
        agent = build_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)
        final_answer = str(run_result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": run_result.messages,
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str))


if __name__ == "__main__":
    main()
