import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_items_by_keyword,
    get_item_id,
    get_year_id,
    get_metric_value,
    compute_percentage_change,
    list_business_units,
    get_unit_metric,
)

###############################################################################
#                 Wrap helper functions as *smolagents* TOOLS                #
###############################################################################


@_make_tool
def search_items_by_keyword_tool(keyword: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Search the *items* catalog for names that contain `keyword`.

    Args:
        keyword: A case-insensitive substring used to match item names.

    Returns:
        A list of tuples *(item_id, item_name)* matching the keyword.  The
        list can be empty if no matches are found.
    """
    return search_items_by_keyword(keyword)


@_make_tool
def get_item_id_tool(item_name: str) -> Optional[int]:
    """Resolve an exact `item_name` to its internal identifier.

    Args:
        item_name: Full item description that should match exactly (case is
            ignored by the underlying DB).

    Returns:
        The *item_id* if the name exists, otherwise **None**.
    """
    return get_item_id(item_name)


@_make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Translate the calendar `year` (e.g. 2012) to an internal *year_id*.

    Args:
        year: Four-digit calendar year.

    Returns:
        The corresponding *year_id* or **None** if the year is absent.
    """
    return get_year_id(year)


@_make_tool
def get_metric_value_tool(item_id: int, year_id: int) -> Optional[float]:
    """Return the numerical value for a given `(item_id, year_id)` pair.

    Args:
        item_id: Primary-key identifier of the financial item.
        year_id: Primary-key identifier of the fiscal year.

    Returns:
        The stored metric value or **None** when the combination is missing.
    """
    return get_metric_value(item_id, year_id)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percent change from `old_value` to `new_value`.

    The formula is ``((new_value − old_value) / old_value) × 100``.

    Args:
        old_value: Starting value (denominator). Must be non-zero.
        new_value: Ending value (numerator part).

    Returns:
        The percentage change (positive for an increase, negative for a drop).
    """
    return compute_percentage_change(old_value, new_value)

###############################################################################
#    Supplementary / distraction tools – not required for the correct plan   #
###############################################################################


@_make_tool
def list_business_units_tool() -> List[str]:
    """List every business-unit name contained in the database.

    Returns:
        A list of strings such as ``["APAC", "EMEA", ...]``.
    """
    return list_business_units()


@_make_tool
def get_unit_metric_tool(unit_name: str, item_keyword: str, year: int) -> Optional[float]:
    """Retrieve a metric for `unit_name` and `year` after fuzzy matching `item_keyword`.

    Warning: This is a *decoy* tool — it is **not** needed for the main task.

    Args:
        unit_name: Exact business-unit name (e.g., "APAC").
        item_keyword: Substring to locate the desired item.
        year: Calendar year.

    Returns:
        The metric value if found, else **None**.
    """
    return get_unit_metric(unit_name, item_keyword, year)


###############################################################################
#                           Agent construction                               #
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to all defined tools."""

    tool_registry = [
        search_items_by_keyword_tool,
        get_item_id_tool,
        get_year_id_tool,
        get_metric_value_tool,
        compute_percentage_change_tool,
        list_business_units_tool,
        get_unit_metric_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        verbosity_level=20,  # prints reasoning when run interactively
        return_full_result=True,
    )


###############################################################################
#                                   CLI                                      #
###############################################################################

def _serialize_messages(msgs: Any) -> List[str]:
    """Best-effort conversion of LLM/agent message objects to strings."""
    try:
        return [str(m) for m in msgs]
    except Exception:  # pragma: no cover
        return [str(msgs)]


def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The *smolagents* RunResult exposes `.output` (final answer) and `.messages`.
    final_answer: str = getattr(result, "output", str(result)).strip()

    tool_calls: Any = None
    for attr in ("tool_call_records", "calls", "tool_calls"):
        if hasattr(result, attr):
            tool_calls = getattr(result, attr)
            break

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": _serialize_messages(getattr(result, "messages", [])),
        "tool_calls": tool_calls,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
