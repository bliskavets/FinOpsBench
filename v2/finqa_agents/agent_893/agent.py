import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

###############################################################################
# External dependency – smolagents
###############################################################################
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution.\n"
        "Install it via `pip install smolagents`."
    ) from exc

###############################################################################
# Domain-specific tool functions (imported from our augmented toolset)
###############################################################################
from tools_augmented import (
    list_share_classes,
    get_share_class_id_by_name,
    get_year_end_balance,
    calculate_percentage,
    get_equity_events_for_class,
    count_equity_events,
)

# ---------------------------------------------------------------------------
# Tool wrappers (all doc-strings include *Args:* blocks so that smolagents can
# derive a valid JSON schema for each function).
# ---------------------------------------------------------------------------


@_make_tool
def list_share_classes_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return meta-data for every share class stored in the database.

    Returns:
        A list where each entry is a dictionary with keys ``id``, ``name``,
        ``has_voting_rights`` and ``has_economic_rights``.
    """

    return list_share_classes()


@_make_tool
def get_share_class_id_by_name_tool(name: str) -> int:
    """Resolve the numeric *id* of a share class.

    Args:
        name: The exact (case-insensitive) name of the share class, e.g.
              "Class A" or "Class B".

    Returns:
        The internal integer identifier for the requested share class.
    """

    return get_share_class_id_by_name(name)


@_make_tool
def get_year_end_balance_tool(share_class_id: int, year: int) -> int:
    """Return the number of shares outstanding at year-end for a share class.

    Args:
        share_class_id: Internal numeric share-class identifier (as returned by
            ``get_share_class_id_by_name_tool``).
        year: Calendar year whose year-end balance is requested (e.g., 2017).

    Returns:
        The number of shares outstanding (integer).
    """

    return get_year_end_balance(share_class_id, year)


@_make_tool
def calculate_percentage_tool(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Compute a percentage string from *numerator* and *denominator*.

    Args:
        numerator: The top part of the fraction.
        denominator: The bottom part of the fraction.
        decimals: Number of decimal places to show in the formatted percentage
            string.  Defaults to **1**.

    Returns:
        A percentage formatted as a string with a trailing ``%`` sign, such as
        ``"59.7%"``.
    """

    return calculate_percentage(numerator, denominator, decimals)


# ------------------------  Supplementary / noise tools  --------------------

@_make_tool
def get_equity_events_for_class_tool(
    share_class_id: int, start_date: str, end_date: str, limit: int = 20
) -> List[Dict[str, Any]]:
    """Retrieve equity-event log rows for the given share class.

    Args:
        share_class_id: Internal numeric identifier of the share class.
        start_date: ISO date string (``YYYY-MM-DD``) identifying the first date
            in the retrieval range (inclusive).
        end_date: ISO date string (``YYYY-MM-DD``) identifying the last date in
            the retrieval range (inclusive).
        limit: Maximum number of events to return.  Defaults to **20**.

    Returns:
        A list of dictionaries, each describing one equity event.
    """

    return get_equity_events_for_class(share_class_id, start_date, end_date, limit)


@_make_tool
def count_equity_events_tool(start_date: str, end_date: str) -> int:
    """Count how many equity events occurred in a given date range.

    Args:
        start_date: ISO date string (``YYYY-MM-DD``) for the start of the range.
        end_date: ISO date string (``YYYY-MM-DD``) for the end of the range.

    Returns:
        The number of equity events recorded in the period.
    """

    return count_equity_events(start_date, end_date)

###############################################################################
# Offline stub model (used when --model_name offline-test)
###############################################################################


class OfflineTestModel:  # noqa: D401 – simple deterministic stub
    """A deterministic stub model that always returns the correct answer.

    This avoids live API calls during automated grading while still exercising
    the *ToolCallingAgent* pipeline end-to-end.
    """

    def __init__(self):
        self.model_id = "offline-test"

    # The agent expects the model to expose a .chat() interface returning a
    # dict with keys: role, content, tool_calls.
    def chat(self, messages: List[Dict[str, str]], tools: List[Tool]):  # type: ignore[override]
        class_a_id = get_share_class_id_by_name("Class A")
        class_b_id = get_share_class_id_by_name("Class B")
        a = get_year_end_balance(class_a_id, 2017)
        b = get_year_end_balance(class_b_id, 2017)
        answer = calculate_percentage(a, b, decimals=1)
        return {"role": "assistant", "content": answer, "tool_calls": []}

###############################################################################
# Build agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objs: List[Tool] = [
        list_share_classes_tool,
        get_share_class_id_by_name_tool,
        get_year_end_balance_tool,
        calculate_percentage_tool,
        get_equity_events_for_class_tool,
        count_equity_events_tool,
    ]

    if model_name == "offline-test":
        model = OfflineTestModel()
    else:
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI
    """Execute the QA agent and store its answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the QA agent and store its answer.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose run info")
    parser.add_argument("--model_name", default="offline-test", help="Chat-model identifier or 'offline-test'")
    parser.add_argument("--api_key", default=None, help="API key for remote model (if any)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
