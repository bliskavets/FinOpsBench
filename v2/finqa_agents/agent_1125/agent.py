import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# smolagents imports (tool wrapper + agent)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – expected in evaluation runtime
    raise ImportError(
        "The 'smolagents' Python package is required. Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific callables (augmented tool set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_movement_types,
    resolve_movement_type_id,
    get_award_movement_shares,
    list_available_years,
    list_price_metrics,
    get_price_metric,
    fetch_misc_note,
    random_misc_notes,
)

###############################################################################
# 1️⃣  Wrap Python functions into *smolagents* Tool objects with COMPLETE
#     doc-strings (required for automatic JSON-schema generation!)
###############################################################################


@_make_tool
def list_movement_types_tool() -> List[tuple]:
    """Return all movement types defined in the database.

    Returns:
        A list where each item is a tuple ``(id, code)`` such as ``(5, 'vested')``.
    """

    return list_movement_types()


@_make_tool
def resolve_movement_type_id_tool(code: str) -> Optional[int]:
    """Translate a *movement-type* code into its numeric identifier.

    Args:
        code: Human-readable movement type (e.g., ``"vested"``).

    Returns:
        The corresponding numeric id, or ``None`` if the code does not exist.
    """

    return resolve_movement_type_id(code)


@_make_tool
def get_award_movement_shares_tool(year: int, movement_type_id: int) -> int:
    """Return the absolute share figure for a specific movement and year.

    Args:
        year: Fiscal year to query (e.g., ``2009``).
        movement_type_id: Numeric id of the movement type as returned by
            :pyfunc:`resolve_movement_type_id_tool`.

    Returns:
        The *absolute* number of shares for that (year, movement_type).
    """

    return get_award_movement_shares(year, movement_type_id)


@_make_tool
def list_available_years_tool() -> List[int]:
    """List all fiscal years for which award-movement data exists.

    Returns:
        A sorted list of years, e.g., ``[2006, 2007, 2008, 2009, 2010]``.
    """

    return list_available_years()


@_make_tool
def list_price_metrics_tool(year: int) -> List[str]:
    """List every price-metric stored for a given year.

    Args:
        year: Fiscal year (e.g., ``2009``).

    Returns:
        A list of metric names such as ``["wa_mv_vesting"]``.
    """

    return list_price_metrics(year)


@_make_tool
def get_price_metric_tool(year: int, metric: str) -> float:
    """Fetch the numeric value of a price metric for the specified year.

    Args:
        year: Fiscal year (e.g., ``2009``).
        metric: Name of the metric (e.g., ``"wa_mv_vesting"``).

    Returns:
        The metric value as a ``float``.
    """

    return get_price_metric(year, metric)


# ---------------------------  Distraction tools  --------------------------- #


@_make_tool
def fetch_misc_note_tool(note_id: int) -> str:
    """Retrieve a miscellaneous *note* (primarily distraction).

    Args:
        note_id: Identifier of the note to fetch.

    Returns:
        The text of the note, or an empty string if it does not exist.
    """

    return fetch_misc_note(note_id)


@_make_tool
def random_misc_notes_tool(limit: int = 5) -> List[str]:
    """Return a random sample of miscellaneous notes.

    Args:
        limit: Maximum number of notes to return (1‒10).

    Returns:
        A list of note strings selected at random.
    """

    return random_misc_notes(limit)


###############################################################################
# 2️⃣  Helper to build the ToolCallingAgent wired to our finance toolset
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ``ToolCallingAgent``.

    Args:
        model_name: OpenAI chat-model id (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:   OpenAI API key (if ``None``, the env var is used).
        api_base:  Alternate base URL for the OpenAI-compatible endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        list_movement_types_tool,
        resolve_movement_type_id_tool,
        get_award_movement_shares_tool,
        list_available_years_tool,
        list_price_metrics_tool,
        get_price_metric_tool,
        fetch_misc_note_tool,
        random_misc_notes_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # generous budget for reasoning and tool calls
        verbosity_level=10,
        return_full_result=True,
    )
    return agent


###############################################################################
# 3️⃣  CLI entry-point – minimal wrapper around the agent
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the finance Q&A agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m)  # type: ignore[attr-defined]
            for m in result.messages
        ],
    }

    # ------------------------------------------------------------------
    # 3️⃣  Persist artefacts
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()