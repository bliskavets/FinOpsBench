import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel  # supplied in the eval environment
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific tool functions imported from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_indices,
    get_index_id_by_exact_name,
    list_year_end_dates,
    get_cumulative_value,
    compute_return_percentage,
    list_all_indices,
    get_holiday_name,
)

###############################################################################
# Tool wrappers – each one **must** have a full docstring with Args / Returns #
###############################################################################


@_tool
def search_indices_tool(keyword: str) -> List[Dict[str, Any]]:  # noqa: D401
    """Search for indices whose *name* contains ``keyword`` (case-insensitive).

    Args:
        keyword: Sub-string that must appear inside the index name.

    Returns:
        A list of dictionaries.  Each dictionary has the keys
        ``id``, ``name``, ``provider`` and ``sector``.
    """
    return search_indices(keyword)


@_tool
def get_index_id_by_exact_name_tool(index_name: str) -> int:  # noqa: D401
    """Return the internal database *id* of an index.

    Args:
        index_name: Exact name of the index (case-insensitive match),
            e.g. ``"S&P 500"``.

    Returns:
        The primary-key integer id that identifies the index inside the
        database.
    """
    return get_index_id_by_exact_name(index_name)


@_tool
def list_year_end_dates_tool(index_id: int) -> List[str]:  # noqa: D401
    """List every 31-Dec-YYYY date that exists for a given index.

    Args:
        index_id: The internal id of the index (as returned by
            ``get_index_id_by_exact_name_tool`` or found in the result of
            ``search_indices_tool``).

    Returns:
        A list of ISO-formatted date strings (``YYYY-MM-DD``) for 31-Dec of
        each year that is present in the database for the chosen index.
    """
    return list_year_end_dates(index_id)


@_tool
def get_cumulative_value_tool(index_id: int, date: str) -> float:  # noqa: D401
    """Fetch the *cumulative_return_val* for ``index_id`` on ``date``.

    Args:
        index_id: Internal id of the index.
        date: ISO date string (``YYYY-MM-DD``) – must correspond to an entry
            in the database.

    Returns:
        The dollar amount that an initial 100-USD investment has grown to on
        the specified date.
    """
    return get_cumulative_value(index_id, date)


@_tool
def compute_return_percentage_tool(initial_value: float, final_value: float) -> float:  # noqa: D401
    """Compute the percentage change from ``initial_value`` to ``final_value``.

    Args:
        initial_value: Starting dollar value.
        final_value:   Ending dollar value.

    Returns:
        Percentage return, e.g. ``80.67`` for an 80.67 % gain.
    """
    return compute_return_percentage(initial_value, final_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal solution
# ---------------------------------------------------------------------------


@_tool
def list_all_indices_tool() -> List[str]:  # noqa: D401
    """Return the names of *all* indices stored in the database (alphabetical)."""
    return list_all_indices()


@_tool
def get_holiday_name_tool(country_code: str, day: str) -> str:  # noqa: D401
    """Look-up the English name of a public holiday.

    Args:
        country_code: ISO country code, e.g. ``"US"``.
        day: ISO date string (``YYYY-MM-DD``).

    Returns:
        Name of the holiday (or raises if not found).  This tool is *irrelevant*
        to the main financial task and exists solely as a distraction.
    """
    return get_holiday_name(country_code, day)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent wired with the wrappers above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a smolagents ``ToolCallingAgent`` equipped with tools."""

    tools: List[Tool] = [
        search_indices_tool,
        get_index_id_by_exact_name_tool,
        list_year_end_dates_tool,
        get_cumulative_value_tool,
        compute_return_percentage_tool,
        list_all_indices_tool,
        get_holiday_name_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – required by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Execute the agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Name of the chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the API (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text("utf-8")

    # 2️⃣  Build the agent and obtain its response
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [msg.dict() if hasattr(msg, "dict") else str(msg) for msg in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
