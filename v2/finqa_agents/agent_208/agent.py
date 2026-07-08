import argparse
import json
import os
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra supplies it
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitive functions imported from *tools_augmented*
# ---------------------------------------------------------------------------
import tools_augmented as _t  # pylint: disable=wrong-import-position

###############################################################################
# Tool wrappers – they MUST have correct JSON-serialisable type hints so the
# OpenAI function-calling schema can be generated without errors.
###############################################################################


@_make_tool
def list_available_schedules_tool() -> List[str]:
    """Return all schedule names contained in the finance database.

    Returns:
        List[str]: A lexicographically-sorted list of schedule names.
    """

    return _t.list_available_schedules()


@_make_tool
def get_schedule_id_tool(schedule_name: str) -> Optional[int]:
    """Resolve *schedule_name* into its internal primary-key identifier.

    Args:
        schedule_name: Exact schedule name as returned by
            ``list_available_schedules_tool``.
    Returns:
        The schedule's integer primary key, or ``None`` if the name does not
        exist.
    """

    return _t.get_schedule_id(schedule_name)


@_make_tool
def get_year_range_tool(start_year: int, end_year: int) -> List[int]:
    """Generate an inclusive list of consecutive years.

    Args:
        start_year: First year in the desired range (e.g., 2007).
        end_year:   Last  year in the desired range (e.g., 2011).
    Returns:
        [start_year, start_year+1, ..., end_year].
    """

    return _t.get_year_range(start_year, end_year)


@_make_tool
def fetch_payments_tool(schedule_id: int, years: List[int]) -> List[List[int]]:
    """Fetch (year, amount) pairs for *schedule_id* limited to *years*.

    The return signature uses ``List[List[int]]`` instead of ``List[Tuple[int,
    int]]`` because JSON arrays cannot directly represent Python tuples in the
    OpenAI function-calling schema.

    Args:
        schedule_id: Primary-key ID of the schedule.
        years:       Calendar years for which amounts are requested.
    Returns:
        A list like ``[[year, amount], ...]`` in ascending-year order. Only rows
        that exist in the database are returned.
    """

    rows: List[Tuple[int, int]] = _t.fetch_payments(schedule_id, years)
    return [[yr, amt] for yr, amt in rows]


@_make_tool
def extract_amounts_tool(payments: List[List[int]]) -> List[int]:
    """Strip the year element, leaving only the monetary amounts.

    Args:
        payments: Output from ``fetch_payments_tool`` – a list of ``[year,
            amount]`` pairs.
    Returns:
        List of amounts (thousands of USD) in the same order.
    """

    # Convert the JSON-serialisable list-of-lists back into tuples expected by
    # the underlying helper.
    tuple_payments = [tuple(p) for p in payments]  # type: ignore[arg-type]
    return _t.extract_amounts(tuple_payments)


@_make_tool
def calculate_total_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of *amounts*.

    Args:
        amounts: List of integer amounts (thousands of USD).
    Returns:
        The total of the list or 0 if the list is empty.
    """

    return _t.calculate_total(amounts)


# ---------------------------------------------------------------------------
# Aggregate Tool objects so that the agent can access them.
# ---------------------------------------------------------------------------
_TOOL_OBJECTS = [
    list_available_schedules_tool,
    get_schedule_id_tool,
    get_year_range_tool,
    fetch_payments_tool,
    extract_amounts_tool,
    calculate_total_tool,
]


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent instance.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent wired to our toolset."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=15,
        verbosity_level=1,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple runner
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI base URL override")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
