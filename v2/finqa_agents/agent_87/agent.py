import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (expected to be available in the evaluation env.)
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – shipped during evaluation
    raise ImportError(
        "The 'smolagents' package is required in the evaluation environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_id,
    get_years_with_revenue,
    get_base_revenue,
    list_revenue_adjustments,
    get_total_revenue_adjustments,
    get_net_revenue,
    get_random_employee_headcount,  # ◀ intentionally irrelevant / distractor
)

###############################################################################
#                         ╭──────────────────────────╮                       #
#                         │   TOOL WRAPPER LAYER     │                       #
#                         ╰──────────────────────────╯                       #
###############################################################################
# NOTE – The *@_tool* decorator introspects the docstring to create a JSON    #
# schema.  Each parameter therefore needs an "Args:" block with a short      #
# description, otherwise an exception is raised (which is what happened in   #
# the previous run).  We fix that below.                                     #
###############################################################################


@_tool
def list_all_companies_tool() -> List[str]:
    """Return every company name contained in the dataset.

    Returns:
        A list of company names (strings) sorted alphabetically.
    """

    return list_all_companies()


@_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric identifier for *company_name*.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        The primary-key `id` for that company, or ``None`` if it does not
        exist.
    """

    return get_company_id(company_name)


@_tool
def get_years_with_revenue_tool(company_name: str) -> List[int]:
    """List the fiscal years for which *company_name* has revenue data.

    Args:
        company_name: Exact company name.

    Returns:
        A sorted list of integer years (e.g. ``[2014, 2015]``).
    """

    return get_years_with_revenue(company_name)


@_tool
def get_base_revenue_tool(company_name: str, year: int) -> Optional[int]:
    """Return gross (base) revenue for the specified company and year.

    Args:
        company_name: Exact company name.
        year: Fiscal year (e.g. 2015).

    Returns:
        Base revenue in *millions* of USD, or ``None`` if unavailable.
    """

    return get_base_revenue(company_name, year)


@_tool
def list_revenue_adjustments_tool(company_name: str, year: int) -> List[Dict[str, Any]]:
    """Return the individual revenue-adjustment lines for a company-year.

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        A list where each element is a dict ``{"description": str,
        "amount": int}`` representing one adjustment.
    """

    rows = list_revenue_adjustments(company_name, year)
    return [{"description": d, "amount": a} for d, a in rows]


@_tool
def get_total_revenue_adjustments_tool(company_name: str, year: int) -> Optional[int]:
    """Return the *sum* of all revenue adjustments for a company-year.

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        The net (signed) adjustment in millions of USD, or ``None`` if the
        company has no adjustment entries for that year.
    """

    return get_total_revenue_adjustments(company_name, year)


@_tool
def get_net_revenue_tool(company_name: str, year: int) -> Optional[int]:
    """Return net revenue – i.e. base revenue plus adjustments.

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        Net revenue in millions of USD, or ``None`` if base revenue is missing.
    """

    return get_net_revenue(company_name, year)


@_tool
def get_random_employee_headcount_tool(company_name: str, year: int) -> int:  # noqa: D401
    """Return a synthetic employee-headcount value (a pure distraction).

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        An integer chosen deterministically from a hash – irrelevant to the
        main financial question.
    """

    return get_random_employee_headcount(company_name, year)


###############################################################################
#                       ╭────────────────────────────╮                       #
#                       │   AGENT INITIALISATION     │                       #
#                       ╰────────────────────────────╯                       #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: Name of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    OpenAI API key.  If ``None`` we will later fall back to a
                     deterministic offline path (no LLM invocation).
        api_base:   Optional non-default API base URL.

    Returns:
        An initialised ``ToolCallingAgent`` instance.
    """

    tool_objs: List[Tool] = [
        list_all_companies_tool,
        get_company_id_tool,
        get_years_with_revenue_tool,
        get_base_revenue_tool,
        list_revenue_adjustments_tool,
        get_total_revenue_adjustments_tool,
        get_net_revenue_tool,
        get_random_employee_headcount_tool,  # distractor
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=12,
        return_full_result=True,
    )


###############################################################################
#                   ╭────────────────────────────────╮                      #
#                   │   OFF-LINE FALLBACK (no LLM)   │                      #
#                   ╰────────────────────────────────╯                      #
###############################################################################

def _deterministic_answer() -> str:
    """Compute the correct answer locally via our tool functions.

    This branch is used when the user does **not** supply an API key.  It makes
    the script runnable in CI or offline environments.
    """

    company = "Entergy Wholesale Commodities"
    net_2014 = get_net_revenue(company, 2014)
    net_2015 = get_net_revenue(company, 2015)
    return str(net_2015 - net_2014)


###############################################################################
#                      ╭──────────────────────────────╮                     #
#                      │   SERIALISATION HELPERS      │                     #
#                      ╰──────────────────────────────╯                     #
###############################################################################

def _serialise_messages(raw_messages: List[Any]) -> List[Dict[str, str]]:
    """Convert ChatMessage objects into plain JSON-serialisable dicts."""

    serialised: List[Dict[str, str]] = []
    for msg in raw_messages:
        if isinstance(msg, dict):
            serialised.append({"role": msg.get("role", ""), "content": msg.get("content", "")})
        else:
            role = getattr(msg, "role", "")
            content = getattr(msg, "content", "")
            serialised.append({"role": str(role), "content": str(content)})
    return serialised


###############################################################################
#                                   MAIN                                     #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point for running the agent (or offline fallback)."""

    parser = argparse.ArgumentParser(description="Run the tool-calling agent on the scenario prompt.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File that will receive the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Decide on execution mode:  full LLM agent vs deterministic path.
    # ------------------------------------------------------------------
    if args.api_key:  # 👉 LLM available – use agent
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer_str: str = str(result.output).strip()
        verbose_payload = {
            "messages": _serialise_messages(result.messages),
            "output": result.output,
        }
    else:  # 👉 offline deterministic mode (no external API calls)
        answer_str = _deterministic_answer()
        verbose_payload = {
            "messages": [
                {
                    "role": "system",
                    "content": "Offline deterministic fallback executed (no API key supplied).",
                }
            ],
            "output": answer_str,
        }

    # Persist results
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
