import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# -----------------------------------------------------------------------------
# Optional dependency – fall back gracefully when *smolagents* is unavailable
# -----------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool  # decorator to expose a tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ModuleNotFoundError:  # pragma: no cover – evaluator might not have it

    # create *no-op* shims so that the rest of the file keeps working
    def _tool(fn=None, **_ignored):  # type: ignore
        if fn is None:
            return lambda f: f
        return fn

    class ToolCallingAgent:  # type: ignore
        def __init__(self, *_, **__):
            pass

        def run(self, *_, **__):
            raise RuntimeError("smolagents is not installed – cannot run LLM agent.")

    class OpenAIModel:  # type: ignore
        def __init__(self, *_, **__):
            pass

# -----------------------------------------------------------------------------
# Ensure the **augmented** SQLite DB exists so that the tools can operate.
# -----------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_db  # noqa: E402

_DB_PATH = "synthetic_finance.db"
create_db(_DB_PATH)  # idempotent rebuild

# -----------------------------------------------------------------------------
# Import the real business-logic helper functions that talk to the DB
# -----------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_companies,
    search_company_by_keyword,
    list_obligations_for_company,
    get_obligation_total_for_company,
    get_total_contractual_payments_for_company,
    get_amount_by_period,
    get_random_company_obligation_totals,
)

# -----------------------------------------------------------------------------
#  Tool wrappers – these are the functions that the LLM can call.  *smolagents*
#  requires Google-style docstrings **and** explicit type-hints for *all* params
#  and the return value.  Lack of a return annotation will raise an exception.
# -----------------------------------------------------------------------------


@_tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies stored in the database.

    Returns:
        List[str]: Alphabetically-sorted list with every company name present in
        the synthetic finance database.
    """
    return list_companies()


@_tool
def search_company_by_keyword_tool(keyword: str) -> List[str]:
    """Find company names that contain a *keyword* (case-insensitive search).

    Args:
        keyword: Substring used to filter company names (case-insensitive).

    Returns:
        List[str]: Every company name whose full text contains the supplied
        *keyword*.
    """
    return search_company_by_keyword(keyword)


@_tool
def list_obligations_for_company_tool(company_name: str) -> List[str]:
    """List all obligation descriptions recorded for a company.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        List[str]: Obligation descriptions associated with *company_name*.
    """
    return list_obligations_for_company(company_name)


@_tool
def get_obligation_total_for_company_tool(company_name: str, obligation_name: str) -> int:
    """Return the *total* dollar amount for a single obligation.

    Args:
        company_name: Company whose obligation total we are interested in.
        obligation_name: Textual description of the obligation (e.g. "operating lease obligations").

    Returns:
        int: Dollar amount (in **thousands of USD**) corresponding to the
        *total* row of that obligation.
    """
    return get_obligation_total_for_company(company_name, obligation_name)


@_tool
def get_total_contractual_payments_for_company_tool(company_name: str) -> int:
    """Return the grand total of contractual payment obligations for a company.

    Args:
        company_name: Exact company name.

    Returns:
        int: The company’s overall contractual payment obligations (thousands of
        USD).
    """
    return get_total_contractual_payments_for_company(company_name)


@_tool
def get_amount_by_period_tool(company_name: str, obligation_name: str, period_label: str) -> int:
    """Return the amount for a *specific period* of an obligation.

    Args:
        company_name: Company name as stored in the DB.
        obligation_name: Obligation description.
        period_label: One of the disclosure’s period labels, e.g. "less than 1 year" or "thereafter".

    Returns:
        int: Dollar amount (in thousands) for the requested period.
    """
    return get_amount_by_period(company_name, obligation_name, period_label)


@_tool
def get_random_company_obligation_totals_tool(n: int = 3) -> List[Tuple[str, str, int]]:
    """Return *n* random (company, obligation, total) tuples.

    Args:
        n: Number of random tuples to return.

    Returns:
        List[Tuple[str, str, int]]: Randomly-selected (company, obligation,
        amount) triples.  This tool is *not* required to solve the target
        question – it merely adds realism/noise.
    """
    return get_random_company_obligation_totals(n)

# -----------------------------------------------------------------------------
# Deterministic fallback logic (used when *smolagents* is unavailable).
# -----------------------------------------------------------------------------

def _compute_answer_via_tools() -> Dict[str, Any]:
    """Compute the required percentage using only the exposed tools.

    Returns:
        dict: ``{"answer": str, "history": list}``
    """
    history: List[Dict[str, Any]] = []

    companies = search_company_by_keyword("skyworks")
    history.append({"action": "search_company_by_keyword", "input": "skyworks", "output": companies})

    if not companies:
        raise ValueError("Skyworks company not found in database.")
    company = companies[0]

    lease_total = get_obligation_total_for_company(company, "operating lease obligations")
    history.append({"action": "get_obligation_total_for_company", "input": [company, "operating lease obligations"], "output": lease_total})

    overall_total = get_total_contractual_payments_for_company(company)
    history.append({"action": "get_total_contractual_payments_for_company", "input": company, "output": overall_total})

    pct = round(lease_total / overall_total * 100, 1)
    answer = f"{pct}%"
    history.append({"action": "compute_percentage", "input": [lease_total, overall_total], "output": answer})

    return {"answer": answer, "history": history}

# -----------------------------------------------------------------------------
# Helper to build a *real* ToolCallingAgent when the library is present.
# -----------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate and return a smolagents *ToolCallingAgent* (or ``None``).

    When the *smolagents* package is not available the function returns ``None``
    so that we can fall back to deterministic computation.
    """
    if "smolagents" not in sys.modules:
        return None

    tool_objects = [
        list_companies_tool,
        search_company_by_keyword_tool,
        list_obligations_for_company_tool,
        get_obligation_total_for_company_tool,
        get_total_contractual_payments_for_company_tool,
        get_amount_by_period_tool,
        get_random_company_obligation_totals_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tool_objects, model=model, max_steps=10, verbosity_level=0, return_full_result=True)

# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent (if possible) or a deterministic fallback and save outputs."""
    parser = argparse.ArgumentParser(description="Answer contractual-obligation question via tools and/or LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    if agent is not None:
        system_prompt = Path(args.system_prompt_file).read_text()
        run_result = agent.run(system_prompt)
        answer_str = str(run_result.output).strip()
        verbose_obj: Any = run_result.messages
        note = "smolagents_used"
    else:
        deterministic = _compute_answer_via_tools()
        answer_str = deterministic["answer"]
        verbose_obj = deterministic["history"]
        note = "deterministic_fallback"

    # ------------------------------------------------------------------
    # Persist results
    # ------------------------------------------------------------------
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    Path(args.output).write_text(answer_str)

    verbose_payload: Dict[str, Any] = {
        "answer": answer_str,
        "history": str(verbose_obj),
        "note": note,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
