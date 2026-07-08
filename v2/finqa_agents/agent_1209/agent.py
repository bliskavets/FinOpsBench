import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents imports (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the test harness must supply smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level business-logic functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_all_schedules,
    find_schedules_by_keyword,
    list_year_labels,
    get_amount_for_year,
    get_schedule_currency,
    compute_percentage,
)

###############################################################################
# Tool wrappers – every function **must** have a docstring compliant with     #
# smolagents’ docstring-to-JSON-schema parser (i.e. list **Args**/Returns).   #
###############################################################################


@_make_tool
def list_all_schedules_tool() -> List[Tuple[int, str]]:
    """Return the IDs and descriptions for *all* schedules in the database.

    This is a discovery helper an agent can invoke to understand which
    schedules exist before drilling down further.

    Returns:
        A list of tuples ``[(schedule_id, description), ...]`` ordered by
        ``schedule_id``.
    """

    return list_all_schedules()


@_make_tool
def find_schedules_by_keyword_tool(keyword: str) -> List[int]:
    """Locate schedules whose description contains *keyword* (case-insensitive).

    Args:
        keyword: The search term to match against schedule descriptions. For
            example, passing ``"operating lease"`` will return the IDs of all
            schedules whose description includes that phrase (regardless of
            case).

    Returns:
        A list of integer ``schedule_id`` values whose description matches the
        supplied keyword. The list is empty if no matches are found.
    """

    return find_schedules_by_keyword(keyword)


@_make_tool
def list_year_labels_tool(schedule_id: int) -> List[str]:
    """List the year labels available for a given schedule.

    Args:
        schedule_id: The ID of the schedule for which year labels should be
            returned.

    Returns:
        A list of strings such as ``["2007", "2008", "total"]`` ordered as
        stored in the database.
    """

    return list_year_labels(schedule_id)


@_make_tool
def get_amount_for_year_tool(schedule_id: int, year_label: str) -> int:
    """Fetch the amount (in thousands of USD) for a particular year label.

    Args:
        schedule_id: Identifier of the schedule that contains the desired row.
        year_label: The row label – e.g. ``"2007"``, ``"thereafter"`` or
            ``"total"`` – to query.

    Returns:
        An integer amount measured in *thousands* of U.S. dollars.
    """

    return get_amount_for_year(schedule_id, year_label)


@_make_tool
def get_schedule_currency_tool(schedule_id: int) -> str:
    """Return the ISO currency code (e.g. ``"USD"``) for *schedule_id*.

    Args:
        schedule_id: The ID of the schedule whose currency you wish to know.

    Returns:
        A three-letter ISO currency code such as ``"USD"`` or ``"EUR"``.
    """

    return get_schedule_currency(schedule_id)


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, decimal_places: int = 1) -> str:
    """Convert two integers into a percentage string.

    Args:
        numerator: The top-line value in the percentage calculation.
        denominator: The bottom-line value in the percentage calculation. Must
            not be zero.
        decimal_places: Number of decimal places to retain (defaults to ``1``).

    Returns:
        A string like ``"15.3%"`` representing ``numerator / denominator * 100``
        rounded half-up to the requested precision.
    """

    return compute_percentage(numerator, denominator, decimal_places)


# ---------------------------------------------------------------------------
# Helper – assemble a ready-to-use ToolCallingAgent wired to the toolbox above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 10,
) -> ToolCallingAgent:
    """Instantiate a smolagents ``ToolCallingAgent`` with our finance tools.

    Args:
        model_name: Name of the chat model to use (passed through to
            ``OpenAIModel``).
        api_key: OpenAI API key (if required by the runtime environment).
        api_base: Alternative base URL for the OpenAI-compatible endpoint.
        max_steps: Safeguard – maximum tool calls / LLM rounds allowed.

    Returns:
        A configured ``ToolCallingAgent`` ready to be prompted.
    """

    tools = [
        list_all_schedules_tool,
        find_schedules_by_keyword_tool,
        list_year_labels_tool,
        get_amount_for_year_tool,
        get_schedule_currency_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=max_steps,
        verbosity_level=20,  # increase to capture richer intermediate traces
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's *final* answer will be stored"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if necessary)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)

    # 3️⃣  Persist the assistant’s *final* answer and a verbose trace
    Path(args.output).write_text(result.output.strip())

    # ``result.messages`` may contain Pydantic objects not JSON-serialisable by default → fallback to str
    Path(args.output_verbose).write_text(
        json.dumps({"messages": str(result.messages)}, indent=2)
    )


if __name__ == "__main__":
    main()