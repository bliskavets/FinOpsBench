import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents -------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool  # decorator to convert a fn → Tool
except ImportError as exc:  # pragma: no cover – installed in evaluation image
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (actual SQL lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_calendar_years,
    get_period_ids_for_year,
    get_period_label,
    search_periods_by_keyword,
    has_reported_balance,
    get_reported_balance,
    get_adjusted_balances,
    list_tax_allowance_components,
)

###############################################################################
# Wrap helper functions as *smolagents* Tools –  every parameter documented  ##
###############################################################################


@_tool
def list_calendar_years_tool() -> List[int]:
    """Return all calendar years that contain valuation-allowance data.

    Returns:
        A sorted list of calendar years (e.g. ``[2014, 2015, 2016]``).
    """
    return list_calendar_years()


@_tool
def get_period_ids_for_year_tool(year: int) -> List[int]:
    """Return period identifiers that fall within the supplied calendar year.

    Args:
        year: Four-digit calendar year (for example ``2014``).

    Returns:
        A list of integer primary-key IDs corresponding to every period that
        belongs to *year*.
    """
    return get_period_ids_for_year(year)


@_tool
def get_period_label_tool(period_id: int) -> str:
    """Return the full human-readable label for a period.

    Args:
        period_id: Integer primary key of the period (as returned by other
            tools).

    Returns:
        The textual label, e.g. ``"balance at may 31 2014"``.
    """
    return get_period_label(period_id)


@_tool
def search_periods_by_keyword_tool(keyword: str) -> List[int]:
    """Find period IDs whose label contains a given keyword (case-insensitive).

    Args:
        keyword: Substring to search for inside the period label (e.g.
            ``"may 31"``).

    Returns:
        A list of matching period IDs.
    """
    return search_periods_by_keyword(keyword)


@_tool
def has_reported_balance_tool(period_id: int) -> bool:
    """Check whether a *reported* (non-adjusted) balance exists for the period.

    Args:
        period_id: Integer identifier of the period.

    Returns:
        ``True`` if at least one reported balance exists, ``False`` otherwise.
    """
    return has_reported_balance(period_id)


@_tool
def get_reported_balance_tool(period_id: int) -> int:
    """Return the reported valuation-allowance balance for a period.

    Args:
        period_id: Integer identifier of the period.

    Returns:
        The reported balance (signed integer, *thousands of USD*).
    """
    return get_reported_balance(period_id)


# ------------------------- Distractor / supplementary -------------------------


@_tool
def get_adjusted_balances_tool(period_id: int) -> List[int]:
    """Return any *adjusted* balances for the period (mainly distractor).

    Args:
        period_id: Integer identifier of the period.

    Returns:
        A list of adjusted balance values (each in thousands of USD).  May be empty.
    """
    return get_adjusted_balances(period_id)


@_tool
def list_tax_allowance_components_tool(period_id: int) -> List[Dict[str, Any]]:
    """Return the component breakdown of the valuation allowance for a period.

    Args:
        period_id: Integer identifier of the period.

    Returns:
        A list of dictionaries – each with keys ``component_name`` and ``component_amt``.
    """
    return list_tax_allowance_components(period_id)


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name: The name / ID of the chat model to use (OpenAI-style).
        api_key:    API key if required by the backend.
        api_base:   Alternate base URL for the API (useful for proxies).

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        list_calendar_years_tool,
        get_period_ids_for_year_tool,
        get_period_label_tool,
        search_periods_by_keyword_tool,
        has_reported_balance_tool,
        get_reported_balance_tool,
        # Distractors
        get_adjusted_balances_tool,
        list_tax_allowance_components_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # higher → more reasoning trace for debugging
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative entry-point
    """Run the LLM-driven agent and persist both answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run valuation-allowance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if using a proxy)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # The smolagents result object exposes `.output` (final answer) and `.messages`
    final_answer = str(getattr(agent_result, "output", agent_result)).strip()

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in getattr(agent_result, "messages", [])],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
