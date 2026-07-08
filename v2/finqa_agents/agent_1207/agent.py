import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party deps (smolagents) -------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides smolagents
    raise ImportError(
        "The 'smolagents' package is required.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented toolset) -------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_name,
    list_available_years_for_company,
    get_reporting_period_id,
    get_translation_adjustment_balance,
    divide_and_round,
    get_revenue,  # <- deliberately irrelevant but exposed
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################


@_make_tool
def find_company_id_by_name_tool(name_snippet: str) -> int:
    """Resolve the internal *company_id* for a fuzzy company-name match.

    Args:
        name_snippet: A substring of the company name to search for
            (case-insensitive, e.g. "Devon 2019").

    Returns:
        The unique integer identifier of the first company whose name
        contains *name_snippet*.
    """
    return find_company_id_by_name(name_snippet)


@_make_tool
def list_available_years_for_company_tool(company_id: int) -> List[int]:
    """List calendar years that have translation-adjustment balances.

    Args:
        company_id: The internal identifier obtained from
            ``find_company_id_by_name_tool``.

    Returns:
        A sorted list of integer years (e.g. ``[2004, 2005, 2006]``).
    """
    return list_available_years_for_company(company_id)


@_make_tool
def get_reporting_period_id_tool(year: int, period_label: str = "December 31") -> int:
    """Translate a *(year, period_label)* pair into an internal *period_id*.

    Args:
        year: Calendar year (e.g. ``2005``).
        period_label: Text label of the reporting period.  Defaults to
            "December 31" because the company reports only year-end data.

    Returns:
        The integer identifier representing the requested reporting period.
    """
    return get_reporting_period_id(year, period_label)


@_make_tool
def get_translation_adjustment_balance_tool(company_id: int, period_id: int) -> float:
    """Fetch the cumulative translation-adjustment balance.

    Args:
        company_id: Internal company identifier.
        period_id: Internal reporting-period identifier.

    Returns:
        The balance in **millions** of U.S. dollars.
    """
    return get_translation_adjustment_balance(company_id, period_id)


@_make_tool
def divide_and_round_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Divide *numerator* by *denominator* and round the result.

    Args:
        numerator: The dividend.
        denominator: The divisor (must be non-zero).
        decimals: Number of decimal places to round to.  Default is ``1``.

    Returns:
        The rounded quotient as a floating-point number.
    """
    return divide_and_round(numerator, denominator, decimals)

###############################################################################
#  Distraction tool – **not required** for the optimal reasoning path        #
###############################################################################


@_make_tool
def get_revenue_tool(company_id: int, period_id: int) -> float:
    """Return a company's total revenue for a given period (irrelevant).

    Args:
        company_id: Internal company identifier.
        period_id: Internal reporting-period identifier.

    Returns:
        Revenue in millions of U.S. dollars.
    """
    return get_revenue(company_id, period_id)


# ---------------------------------------------------------------------------
# Helper to assemble the agent ----------------------------------------------
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to the above wrappers."""

    tool_objects = [
        find_company_id_by_name_tool,
        list_available_years_for_company_tool,
        get_reporting_period_id_tool,
        get_translation_adjustment_balance_tool,
        divide_and_round_tool,
        get_revenue_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=10,  # small trace saved to ``output_verbose``
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Main CLI entry-point -------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the QA agent for the Devon-2019 ratio task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chat model")
    parser.add_argument("--api_base", default=None, help="Base URL for the chat-completion API")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent --------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_run = agent.run(system_prompt)

    final_answer: str = str(agent_run.output).strip()

    # 3️⃣  Persist outputs --------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_run.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
