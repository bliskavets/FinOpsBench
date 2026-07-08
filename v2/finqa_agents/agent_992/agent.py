import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents – thin wrapper around an LLM that can call python tools
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our *augmented* tool layer.  We
# expose ONLY the functions relevant to the current question so that the agent
# must reason with the proper abstractions.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_fiscal_years,
    list_obligation_categories,
    get_obligation_amount,
    get_total_obligations,
    get_core_obligation_categories,
    list_company_obligations,
    calculate_percentage_of_category,
    get_currency_rate,
)

###############################################################################
#                        T O O L   W R A P P E R S                            #
# Each wrapper has a *complete* docstring (Args / Returns) so that smolagents  #
# can derive a JSON-schema for the tool signature without raising an error.    #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the list of company names stored in the database.

    Returns:
        List[str]: All company names ordered alphabetically.
    """
    return list_companies()


@_make_tool
def list_fiscal_years_tool(company: str) -> List[int]:
    """Return the fiscal years with contractual-obligation data for *company*.

    Args:
        company (str): Exact company name as returned by ``list_companies_tool``.

    Returns:
        List[int]: Sorted list of calendar years (e.g. ``[2008, 2009, 2010]``).
    """
    return list_fiscal_years(company)


@_make_tool
def list_obligation_categories_tool(company: str, core_only: bool = True) -> List[str]:
    """Return obligation categories recorded for *company*.

    Args:
        company (str): Company name.
        core_only (bool, optional): If **True** (default) only categories marked
            as *core* in the schema are returned.  When **False**, all
            categories (including noise) are listed.

    Returns:
        List[str]: Obligation category names.
    """
    return list_obligation_categories(company, core_only=core_only)


@_make_tool
def get_obligation_amount_tool(company: str, year: int, category: str) -> float:
    """Return the dollar amount (in millions) for a given triple.

    Args:
        company (str): Company name.
        year (int): Calendar year (*9999* represents the "thereafter" bucket).
        category (str): Obligation category.

    Returns:
        float: Amount in millions of USD.
    """
    return get_obligation_amount(company, year, category)


@_make_tool
def get_total_obligations_tool(company: str, year: int) -> float:
    """Return the *total* contractual obligations for *company* / *year*.

    Args:
        company (str): Company name.
        year (int): Calendar year.

    Returns:
        float: Total obligations (in millions).
    """
    return get_total_obligations(company, year)


@_make_tool
def get_core_obligation_categories_tool() -> List[str]:
    """Return the list of obligation categories flagged as *core* in the schema.

    Returns:
        List[str]: Core obligation category names.
    """
    return get_core_obligation_categories()


@_make_tool
def list_company_obligations_tool(company: str, year: int, core_only: bool = True) -> Dict[str, float]:
    """Return a mapping *category → amount* for *company* / *year*.

    Args:
        company (str): Company name.
        year (int): Calendar year.
        core_only (bool, optional): Limit to core categories when **True**.

    Returns:
        Dict[str, float]: Mapping from category to amount (millions USD).
    """
    return list_company_obligations(company, year, core_only=core_only)


@_make_tool
def calculate_percentage_of_category_tool(company: str, year: int, category: str) -> float:
    """Calculate how much *category* represents of the *total* obligations.

    Args:
        company (str): Company name.
        year (int): Calendar year.
        category (str): Obligation category whose share is computed.

    Returns:
        float: Percentage (unrounded, e.g. ``75.83``).
    """
    return calculate_percentage_of_category(company, year, category)


@_make_tool
def get_currency_rate_tool(code: str) -> float:
    """Return the USD exchange-rate for *code* (ISO currency).

    Args:
        code (str): ISO 4217 currency code (e.g. ``"EUR"``).

    Returns:
        float: USD-per-unit exchange rate.
    """
    return get_currency_rate(code)


###############################################################################
#                           A G E N T   B U I L D E R                         #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Factory that wires up the ToolCallingAgent with our public tools.

    Args:
        model_name (str): HuggingFace / OpenAI chat-model ID.
        api_key (Optional[str]): API key (if required by the backend).
        api_base (Optional[str]): Alternative API base (Azure / proxy).

    Returns:
        ToolCallingAgent: Configured agent instance ready to ``run``.
    """

    tool_objs = [
        list_companies_tool,
        list_fiscal_years_tool,
        list_obligation_categories_tool,
        get_obligation_amount_tool,
        get_total_obligations_tool,
        get_core_obligation_categories_tool,
        list_company_obligations_tool,
        calculate_percentage_of_category_tool,
        get_currency_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,            # Enough for multi-hop reasoning but bounded
        verbosity_level=20,      # Capture reasoning chain for inspection
        return_full_result=True, # We want the trace in tests
    )
    return agent


###############################################################################
#                         C L I   E N T R Y ‑ P O I N T                      #
###############################################################################

def main() -> None:  # noqa: D401 – CLI entry-point
    """Run the LLM-powered agent and persist both the final answer and a verbose
    reasoning / tool-call trace so that evaluation scripts can compare them
    against the ground-truth solution.
    """

    parser = argparse.ArgumentParser(description="Run the finance-QA ToolCallingAgent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning/tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # 2️⃣  Build & invoke agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # Compact JSON payload with the trace (messages may include non-serialisable
    # objects, so we fall back to str() for safety).
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }

    # ---------------------------------------------------------------------
    # 3️⃣  Persist results
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()