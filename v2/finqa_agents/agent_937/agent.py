import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple

# ---------------------------------------------------------------------------
# 3rd-party dependency provided by the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` to run the agent."
    ) from exc

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_change_id_for_year,
    get_headline_change_amount,
    get_cause_ids_by_keyword,
    list_causes_for_change,
    get_breakdown_amount,
    get_breakdown_amount_by_keyword,
    list_years_with_increase,
    get_total_breakdown_for_change,
)

# ---------------------------------------------------------------------------
# Each helper is wrapped with @tool so that the LLM can invoke it.  The
# docstrings MUST contain an "Args:" / "Returns:" section for smolagents to
# auto-generate a JSON schema.  Omitting a parameter description results in a
# DocstringParsingException (the error we are fixing now).
# ---------------------------------------------------------------------------


@_make_tool
def find_change_id_for_year_tool(year: int, direction: Optional[str] = None) -> int:
    """Retrieve the internal identifier of the *net-cash-investing* change.

    Args:
        year: Fiscal year to look up (e.g. ``2003``).
        direction: Optional filter – pass ``"increase"`` or ``"decrease"`` to
            restrict the search.  When *None*, any direction is accepted.

    Returns:
        The integer **id** of the matching record in ``investing_activity_changes``.
    """

    return find_change_id_for_year(year, direction)


@_make_tool
def get_headline_change_amount_tool(change_id: int) -> float:
    """Return the absolute headline amount for a given change record.

    Args:
        change_id: Identifier as returned by ``find_change_id_for_year_tool``.

    Returns:
        Amount of the change in **millions of USD**.
    """

    return get_headline_change_amount(change_id)


@_make_tool
def get_cause_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Find cause identifiers whose name contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for inside the ``causes.name`` column.

    Returns:
        A list of integer **cause_id** values matching the keyword.  The list
        can be empty if nothing matches.
    """

    return get_cause_ids_by_keyword(keyword)


@_make_tool
def list_causes_for_change_tool(change_id: int) -> List[Tuple[int, str, float]]:
    """List every cause that contributes to a specific change record.

    Args:
        change_id: Identifier obtained from ``find_change_id_for_year_tool``.

    Returns:
        A list of tuples ``(cause_id, cause_name, amount_million)``.
    """

    return list_causes_for_change(change_id)


@_make_tool
def get_breakdown_amount_tool(change_id: int, cause_id: int) -> float:
    """Return the portion of the change attributed to a single cause.

    Args:
        change_id: Identifier of the headline change record.
        cause_id:  Identifier of the cause (from the ``causes`` table).

    Returns:
        Contribution amount in **millions of USD**.  Raises if the pair does not
        exist in the database.
    """

    return get_breakdown_amount(change_id, cause_id)


@_make_tool
def get_breakdown_amount_by_keyword_tool(
    year: int, keyword: str, direction: Optional[str] = None
) -> float:
    """Convenience helper – contribution of all causes containing *keyword*.

    Args:
        year: Fiscal year of interest.
        keyword: Sub-string to search inside cause names.
        direction: Optional direction filter ("increase"/"decrease").

    Returns:
        Sum of contribution amounts (in millions of USD) for all matching
        causes in the selected year.
    """

    return get_breakdown_amount_by_keyword(year, keyword, direction)


# ------------------------------
# Extra / potentially distracting tools
# ------------------------------


@_make_tool
def list_years_with_increase_tool() -> List[int]:
    """Return all fiscal years that show an *increase* in the metric.

    Returns:
        A list of years sorted in ascending order, where the ``direction``
        column is "increase".
    """

    return list_years_with_increase()


@_make_tool
def get_total_breakdown_for_change_tool(change_id: int) -> float:
    """Sum *all* breakdown rows for the specified change_id.

    Args:
        change_id: Identifier from ``investing_activity_changes``.

    Returns:
        The arithmetic sum (can be negative) of every breakdown component for
        the change.
    """

    return get_total_breakdown_for_change(change_id)


# ---------------------------------------------------------------------------
# Agent factory – wires tools to a chat-model via smolagents
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ``ToolCallingAgent`` configured with our toolset.

    Args:
        model_name: HuggingFace / OpenAI chat-model identifier.
        api_key:    API key for the provider (if required).
        api_base:   Alternative base URL for the API (optional).

    Returns:
        A fully-configured ``ToolCallingAgent`` ready for inference.
    """

    tools = [
        find_change_id_for_year_tool,
        get_headline_change_amount_tool,
        get_cause_ids_by_keyword_tool,
        list_causes_for_change_tool,
        get_breakdown_amount_tool,
        get_breakdown_amount_by_keyword_tool,
        list_years_with_increase_tool,
        get_total_breakdown_for_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=20,  # include reasoning & tool-call trace
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the QA agent and persist its outputs (answer + verbose trace)."""

    parser = argparse.ArgumentParser(description="Run the investing-activities QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="API key for the provider (if needed).")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist the final answer
    Path(args.output).write_text(agent_result.output.strip())

    # 4️⃣  Persist the verbose trace (messages list may include Pydantic objects)
    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()