import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluator is expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_repurchase,
    list_quarters_for_year,
    list_months_in_quarter,
    get_month_name,
    get_monthly_repurchase_data,
    get_withheld_shares,      # distractor
    get_quarterly_totals,     # optional shortcut
)

################################################################################
# Tool wrappers – each becomes an LLM-callable tool
################################################################################


@_make_tool
def list_years_with_repurchase_tool() -> List[int]:
    """Return every fiscal year that contains any share-repurchase activity.

    Returns:
        A list of fiscal years, sorted in ascending order, for which at least
        one month includes a share-repurchase record.
    """
    return list_years_with_repurchase()


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """List the quarters that have repurchase data for a given year.

    Args:
        year: The fiscal year (e.g., 2015).

    Returns:
        A list of quarter numbers (1-4) that contain at least one month with
        share-repurchase information for the specified *year*.
    """
    return list_quarters_for_year(year)


@_make_tool
def list_months_in_quarter_tool(year: int, quarter: int) -> List[int]:
    """Return opaque *month_id* values for every month in the given quarter.

    Args:
        year:  Fiscal year (e.g., 2015).
        quarter: Quarter number (1-4).

    Returns:
        A list of integer month_id values (internal primary keys).  These IDs
        can be fed into other tools such as `get_monthly_repurchase_data_tool`.
    """
    return list_months_in_quarter(year, quarter)


@_make_tool
def get_month_name_tool(month_id: int) -> str:
    """Translate an internal *month_id* into a human-readable month name.

    Args:
        month_id: The opaque identifier returned by
            `list_months_in_quarter_tool`.

    Returns:
        The English month name in lowercase (e.g., "october").
    """
    return get_month_name(month_id)


@_make_tool
def get_monthly_repurchase_data_tool(month_id: int) -> Dict[str, Any]:
    """Retrieve the share-repurchase data for a single month.

    Args:
        month_id: Identifier for the month of interest.

    Returns:
        A dictionary with two keys:
            "shares"         – Number of shares repurchased (int).
            "average_price"  – Average price per share in USD (float).
    """
    return get_monthly_repurchase_data(month_id)


# ───── Distractor / auxiliary tools ──────────────────────────────────────────
@_make_tool
def get_withheld_shares_tool(month_id: int) -> int:
    """Return the count of tax-withheld shares for the month (distractor).

    Args:
        month_id: Identifier of the month.

    Returns:
        Number of withheld shares (int).
    """
    return get_withheld_shares(month_id)


@_make_tool
def get_quarterly_totals_tool(year: int, quarter: int) -> Dict[str, Any]:
    """Return a pre-computed share-repurchase summary for a quarter.

    Args:
        year: Fiscal year (e.g., 2015).
        quarter: Quarter number (1-4).

    Returns:
        Dictionary with keys:
            "total_shares"       – Total shares repurchased in the quarter.
            "weighted_avg_price" – Weighted-average price per share (USD).
    """
    return get_quarterly_totals(year, quarter)

################################################################################
# Helper – construct the ToolCallingAgent
################################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired up to our tool wrappers.

    Args:
        model_name: Chat-model name recognised by the `OpenAIModel` wrapper.
        api_key:    OpenAI / compatible API key (optional in eval env).
        api_base:   Custom base URL for OpenAI-compatible endpoints (optional).

    Returns:
        A configured `ToolCallingAgent` instance ready for inference.
    """

    tool_registry = [
        list_years_with_repurchase_tool,
        list_quarters_for_year_tool,
        list_months_in_quarter_tool,
        get_month_name_tool,
        get_monthly_repurchase_data_tool,
        get_withheld_shares_tool,
        get_quarterly_totals_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,          # optimal chain ~5; allow headroom
        verbosity_level=20,    # capture reasoning & tool-call history
        return_full_result=True,
    )

################################################################################
# CLI entry-point
################################################################################

def _serialise_messages(msgs: List[Any]) -> List[Any]:
    """Convert `msgs` to a JSON-serialisable structure."""
    serialised: List[Any] = []
    for m in msgs:
        try:
            json.dumps(m)  # type: ignore[arg-type]
            serialised.append(m)
        except TypeError:
            serialised.append(str(m))
    return serialised


def main() -> None:
    """Run the LLM agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / compatible chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist answer and verbose trace
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": _serialise_messages(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
